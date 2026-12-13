"""Declared homogeneous nozzle material for ray visibility, not a wave solver.

Union of the finite main annulus (branch bore removed), the branch annulus
trimmed at the main bore, and the declared root/cap weld loft. Segment tests
use analytic cylinder intervals and tetrahedron clipping, not point sampling.
Scattering by the junction/free weld surfaces is not calculated here.
"""
import numpy as np
from tube_access import frame,to_local,to_world


def merge(intervals,tolerance=1e-10):
    result=[]
    for lo,hi in sorted((max(0.,a),min(1.,b)) for a,b in intervals if a<=b and b>=0 and a<=1):
        if result and lo<=result[-1][1]+tolerance:result[-1]=(result[-1][0],max(result[-1][1],hi))
        else:result.append((lo,hi))
    return result


def intersect(a,b):
    return merge([(max(lo,x),min(hi,y)) for lo,hi in a for x,y in b if max(lo,x)<=min(hi,y)])


def subtract(a,b):
    result=list(a)
    for x,y in b:
        next_result=[]
        for lo,hi in result:
            if y<=lo or x>=hi:next_result.append((lo,hi));continue
            if lo<x:next_result.append((lo,x))
            if y<hi:next_result.append((y,hi))
        result=next_result
    return merge(result)


def cylinder_inside(a,b,radius):
    d=b-a;A=float(d[:2]@d[:2]);B=2*float(a[:2]@d[:2]);C=float(a[:2]@a[:2]-radius**2)
    if A<1e-24:return [(0.,1.)] if C<=1e-9 else []
    disc=B*B-4*A*C
    if disc<0:return []
    delta=np.sqrt(max(0.,disc));return merge([((-B-delta)/(2*A),(-B+delta)/(2*A))])


def axial(a,b,low,high):
    d=b[2]-a[2]
    if abs(d)<1e-14:return [(0.,1.)] if low<=a[2]<=high else []
    return merge([tuple(sorted(((low-a[2])/d,(high-a[2])/d)))])


class Domain:
    def __init__(self,case):
        self.geometry=case['geometry'];self.branch=frame(self.geometry,'BRANCH')
        self.outer=self.geometry['main_OD_mm']/2;self.inner=self.outer-self.geometry['main_thickness_mm']
        self.branch_outer=self.branch['radius_mm'];self.branch_inner=self.branch_outer-self.branch['thickness_mm']
        self.tets=self.inverse=None
        if case.get('joint_profiles',{}).get('meshes'):
            from coverage_geometry import tetrahedra
            self.tets,bases,*_=tetrahedra(case);self.inverse=np.linalg.inv(bases)

    def _base_intervals(self,a,b):
        la,lb=to_local(np.array([a,b]),self.branch)
        branch_bore=intersect(cylinder_inside(la,lb,self.branch_inner),axial(la,lb,0,self.branch['axial_limits_mm'][1]))
        main=subtract(cylinder_inside(a,b,self.outer),cylinder_inside(a,b,self.inner-1e-8))
        main=intersect(main,axial(a,b,-self.geometry['main_length_mm']/2,self.geometry['main_length_mm']/2))
        main=subtract(main,branch_bore)
        barrel=subtract(cylinder_inside(la,lb,self.branch_outer),cylinder_inside(la,lb,self.branch_inner-1e-8))
        barrel=intersect(barrel,axial(la,lb,*self.branch['axial_limits_mm']))
        barrel=subtract(barrel,cylinder_inside(a,b,self.inner-1e-8))
        return merge(main+barrel)

    def intervals(self,a,b):
        a,b=np.asarray(a,float),np.asarray(b,float);result=self._base_intervals(a,b)
        if result==[(0.,1.)] or self.tets is None:return result
        initial=np.einsum('nij,nj->ni',self.inverse,a-self.tets[:,0,:])
        delta=np.einsum('nij,j->ni',self.inverse,b-a)
        weights=np.column_stack((1-initial.sum(axis=1),initial));slopes=np.column_stack((-delta.sum(axis=1),delta))
        lo=np.zeros(len(weights));hi=np.ones(len(weights));valid=np.ones(len(weights),bool)
        for j in range(4):
            w,d=weights[:,j],slopes[:,j];flat=abs(d)<1e-14;valid&=~flat|(w>=-1e-9)
            crossing=np.divide(-1e-9-w,d,out=np.zeros_like(d),where=~flat)
            lo=np.maximum(lo,np.where(d>1e-14,crossing,0));hi=np.minimum(hi,np.where(d< -1e-14,crossing,1))
        valid&=lo<=hi
        return merge(result+list(zip(lo[valid],hi[valid])))

    def contains(self,point):
        return bool(self.intervals(point,point))

    def segment_covered(self,a,b):
        intervals=self.intervals(a,b)
        tolerance=1e-6/max(1.,np.linalg.norm(np.asarray(b)-a))
        return len(intervals)==1 and intervals[0][0]<=tolerance and intervals[0][1]>=1-tolerance

    def free_surface(self,point,outward):
        p,n=np.asarray(point,float),np.asarray(outward,float);step=1e-4
        return self.contains(p-step*n) and not self.contains(p+step*n)

    def local_path_valid(self,path,surface='BRANCH'):
        access=frame(self.geometry,surface)
        if 'points_mm' in path:local=np.asarray(path['points_mm'],float)
        else:
            local=[path['source_mm'],path['entry_mm']]
            if 'reflection_mm' in path:local.append(path['reflection_mm'])
            local=np.array([*local,path['target_mm']],float)
        points=to_world(local,access);entry=local[1];r=np.linalg.norm(entry[:2])
        entry_outward=np.r_[entry[:2]/r,0.]@access['rotation'].T
        if not self.free_surface(points[1],entry_outward):return False
        # The wedge leg must not traverse another steel surface first.
        if any(lo<1-1e-7 and hi>1e-7 for lo,hi in self.intervals(points[0],points[1])):return False
        if any(not self.segment_covered(a,b) for a,b in zip(points[1:-1],points[2:])):return False
        for i,p in enumerate(local[2:-1],1):
            n=np.r_[p[:2]/np.linalg.norm(p[:2]),0.] * (-1 if i%2 else 1)
            if not self.free_surface(points[i+1],n@access['rotation'].T):return False
        return True

    def geometric_route_valid(self,route,surface='BRANCH'):
        access=frame(self.geometry,surface);points=np.array(route['points_mm'],float)
        local=to_local(points,access);entry=local[0]
        n=np.r_[entry[:2]/np.linalg.norm(entry[:2]),0.]@access['rotation'].T
        if not self.free_surface(points[0],n):return False
        if any(not self.segment_covered(a,b) for a,b in zip(points[:-1],points[1:])):return False
        for i,p in enumerate(local[1:-1],1):
            n=np.r_[p[:2]/np.linalg.norm(p[:2]),0.] * (-1 if i%2 else 1)
            if not self.free_surface(points[i],n@access['rotation'].T):return False
        return True
