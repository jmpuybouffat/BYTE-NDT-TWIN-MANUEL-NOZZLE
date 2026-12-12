"""Vectorised joint entry/reflection Fermat search, without ray interpolation.

Same five seeds, derivatives, tolerances and visibility tests as the scalar
reference. Incomplete seed convergence falls back to that reference per target.
"""
import math
import numpy as np
from .wedge_reflected_paths import solve_paths,_record


def _surface(parameters,radius):
    a=parameters[:,0]/radius;c=np.cos(a);s=np.sin(a)
    radial=np.stack((c,s,np.zeros(len(a))),axis=1)
    q=radius*radial;q[:,2]=parameters[:,1]
    j=np.zeros((len(a),3,2));j[:,0,0]=-s;j[:,1,0]=c;j[:,2,1]=1
    return q,j,-radial/radius


def _terms(parameters,source,targets,speeds,outer,inner):
    q,jq,kq=_surface(parameters[:,:2],outer);r,jr,kr=_surface(parameters[:,2:],inner)
    delta=np.stack((q-source,r-q,targets-r),axis=1);lengths=np.linalg.norm(delta,axis=2)
    if np.any(lengths<1e-7):raise ValueError('Degenerate path leg')
    directions=delta/lengths[:,:,None];d1,d2,d3=directions.transpose(1,0,2)
    matrices=(np.eye(3)-np.einsum('nli,nlj->nlij',directions,directions))/(lengths*speeds)[:,:,None,None]
    gq=d1/speeds[0]-d2/speeds[1];gr=d2/speeds[1]-d3/speeds[2]
    gradient=np.concatenate((np.einsum('nci,nc->ni',jq,gq),np.einsum('nci,nc->ni',jr,gr)),axis=1)
    h=np.empty((len(q),4,4));h[:,:2,:2]=np.einsum('nci,ncd,ndj->nij',jq,matrices[:,0]+matrices[:,1],jq)
    h[:,2:,2:]=np.einsum('nci,ncd,ndj->nij',jr,matrices[:,1]+matrices[:,2],jr)
    h[:,0,0]+=np.einsum('ni,ni->n',gq,kq);h[:,2,2]+=np.einsum('ni,ni->n',gr,kr)
    h[:,:2,2:]=-np.einsum('nci,ncd,ndj->nij',jq,matrices[:,1],jr);h[:,2:,:2]=h[:,:2,2:].transpose(0,2,1)
    return q,r,np.sum(lengths/speeds,axis=1),gradient,h


def solve_paths_batch(steel,wedge,source_mm,targets_mm,mode_in='T',mode_out='T',*,outer_radius_mm=200.,thickness_mm=20.):
    source=np.asarray(source_mm,float);targets=np.asarray(targets_mm,float)
    if source.shape!=(3,) or not np.isfinite(source).all() or targets.ndim!=2 or targets.shape[1]!=3 or not len(targets) or not np.isfinite(targets).all():raise ValueError('Finite source and nonempty target 3-vectors required')
    outer=outer_radius_mm;inner=outer-thickness_mm
    if mode_in not in ('P','T') or mode_out not in ('P','T') or not all(math.isfinite(v) and v>0 for v in (outer,thickness_mm)) or inner<=0:raise ValueError('Invalid modes or cylinder geometry')
    radii=np.linalg.norm(targets[:,:2],axis=1)
    if np.linalg.norm(source[:2])<=outer or np.any(radii<=inner) or np.any(radii>=outer):raise ValueError('Source outside cylinder and targets inside steel wall required')
    a1=math.atan2(source[1],source[0]);da=(np.arctan2(targets[:,1],targets[:,0])-a1+np.pi)%(2*np.pi)-np.pi
    fraction=np.array([0.,.2,.5,.8,1.]);delta_z=targets[:,2]-source[2]
    parameters=np.stack((outer*(a1+da[:,None]*fraction),source[2]+delta_z[:,None]*fraction,
        np.broadcast_to(inner*(a1+da[:,None]*.6),(len(targets),5)),
        np.broadcast_to(source[2]+delta_z[:,None]*.6,(len(targets),5))),axis=-1).reshape(-1,4)
    repeated=np.repeat(targets,5,axis=0);done=np.zeros(len(parameters),bool);failed=done.copy();iterations=np.zeros(len(parameters),int)
    speeds=np.array([wedge.longitudinal,steel.speed(mode_in),steel.speed(mode_out)])/1000
    for iteration in range(80):
        indices=np.flatnonzero(~done&~failed)
        if not len(indices):break
        try:_,_,_,g,h=_terms(parameters[indices],source,repeated[indices],speeds,outer,inner)
        except ValueError:failed[indices]=True;break
        residual=np.linalg.norm(g,axis=1);converged=residual<1e-12
        done[indices[converged]]=True;iterations[indices]=iteration+1
        keep=~converged;indices=indices[keep];g=g[keep];h=h[keep];residual=residual[keep]
        if not len(indices):continue
        determinant=np.linalg.det(h);valid=np.isfinite(determinant)&(abs(determinant)>1e-30)
        failed[indices[~valid]]=True;indices=indices[valid];g=g[valid];h=h[valid];residual=residual[valid]
        if not len(indices):continue
        try:step=np.linalg.solve(h,-g[:,:,None])[:,:,0]
        except np.linalg.LinAlgError:failed[indices]=True;break
        step*=np.minimum(1,outer*.2/np.maximum(np.linalg.norm(step,axis=1),1e-300))[:,None]
        accepted=np.zeros(len(indices),bool)
        for power in range(20):
            pending=np.flatnonzero(~accepted)
            if not len(pending):break
            trial=parameters[indices[pending]]+step[pending]*2.**(-power)
            try:new=_terms(trial,source,repeated[indices[pending]],speeds,outer,inner)
            except ValueError:break
            improve=np.linalg.norm(new[3],axis=1)<residual[pending]
            chosen=pending[improve];parameters[indices[chosen]]=trial[improve];accepted[chosen]=True
        failed[indices[~accepted]]=True
    good=done.reshape(-1,5).all(axis=1)
    good_rows=np.flatnonzero(np.repeat(good,5));final=None
    if len(good_rows):
        compact=_terms(parameters[good_rows],source,repeated[good_rows],speeds,outer,inner)
        final=[np.empty((len(parameters),)+value.shape[1:],dtype=value.dtype) for value in compact]
        for array,value in zip(final,compact):array[good_rows]=value
    results=[]
    for node,target in enumerate(targets):
        rows=np.arange(node*5,node*5+5)
        if not good[node]:
            results.append(solve_paths(steel,wedge,source,target,mode_in,mode_out,outer_radius_mm=outer,thickness_mm=thickness_mm));continue
        q,r,time,g,h=[value[rows] for value in final];paths=[]
        for i in range(5):
            if any(np.linalg.norm(q[i]-np.array(p['entry_mm']))+np.linalg.norm(r[i]-np.array(p['reflection_mm']))<1e-5 for p in paths):continue
            path=_record(source,target,speeds,mode_in,mode_out,'cylinder',outer,thickness_mm,q[i],r[i],time[i],g[i],h[i],int(iterations[rows[i]]))
            if path:paths.append(path)
        results.append(sorted(paths,key=lambda p:p['time_us']))
    return results
