"""Joint Fermat rays through a wedge and alternating cylindrical free walls.

Every contact/reflection coordinate is solved together. This is a radiative
geometrical field, not a bounded-nozzle Green function. Searches are seeded,
not exhaustive; grazing, caustic and obstructed rays are rejected.
"""
import math
import numpy as np
from .elastic_interface import solve
from .reflected_paths import segment_in_wall
from .reflected_green import reflection_dyad, stationary_factor


def terms(parameters, source, targets, speeds, geometry, outer, thickness):
    """Batched analytic time, gradient and coupled block-tridiagonal Hessian.

    Coordinates are mm, speeds mm/us. The resulting Hessian is numerically
    also in s/m². Surface zero is the contact; subsequent surfaces alternate
    inner/outer starting with the inner wall.
    """
    p=np.asarray(parameters,float);targets=np.asarray(targets,float)
    count=len(speeds)-1
    q=[];jac=[];curvature=[]
    for i in range(count):
        uv=p[:,2*i:2*i+2];radius=outer-(thickness if i%2 else 0)
        j=np.zeros((len(p),3,2));k=np.zeros((len(p),3))
        if geometry=='plane':
            point=np.column_stack((uv,np.full(len(p),thickness if i%2 else 0)))
            j[:,0,0]=j[:,1,1]=1
        else:
            a=uv[:,0]/radius;radial=np.column_stack((np.cos(a),np.sin(a),np.zeros(len(p))))
            point=radius*radial;point[:,2]=uv[:,1]
            j[:,0,0]=-radial[:,1];j[:,1,0]=radial[:,0];j[:,2,1]=1;k=-radial/radius
        q.append(point);jac.append(j);curvature.append(k)
    points=np.stack((np.broadcast_to(source,(len(p),3)),*q,targets),axis=1)
    delta=np.diff(points,axis=1);length=np.linalg.norm(delta,axis=2)
    if np.any(length<1e-7):raise ValueError('Degenerate path leg')
    directions=delta/length[:,:,None]
    matrices=(np.eye(3)-np.einsum('nli,nlj->nlij',directions,directions))/(length*speeds)[:,:,None,None]
    gradient=np.zeros_like(p);h=np.zeros((len(p),2*count,2*count))
    for i in range(count):
        sl=slice(2*i,2*i+2);g=directions[:,i]/speeds[i]-directions[:,i+1]/speeds[i+1]
        gradient[:,sl]=np.einsum('nci,nc->ni',jac[i],g)
        h[:,sl,sl]=np.einsum('nci,ncd,ndj->nij',jac[i],matrices[:,i]+matrices[:,i+1],jac[i])
        h[:,2*i,2*i]+=np.einsum('nc,nc->n',g,curvature[i])
        if i:
            cross=-np.einsum('nci,ncd,ndj->nij',jac[i-1],matrices[:,i],jac[i])
            h[:,2*i-2:2*i,sl]=cross;h[:,sl,2*i-2:2*i]=cross.transpose(0,2,1)
    return points,np.sum(length/speeds,axis=1),gradient,h


def _record(points,time,g,h,speeds,modes,geometry,outer,thickness,visibility=None):
    delta=np.diff(points,axis=0);length=np.linalg.norm(delta,axis=1);directions=delta/length[:,None]
    entry=np.array([0.,0.,1.]) if geometry=='plane' else -np.r_[points[1,:2]/outer,0.]
    if min(directions[0]@entry,directions[1]@entry)<=1e-8:return None
    normals=[]
    for i in range(1,len(modes)):
        normal=np.array([0.,0.,1. if i%2 else -1.]) if geometry=='plane' else np.r_[points[i+1,:2]/(outer-thickness if i%2 else outer),0.]*(-1 if i%2 else 1)
        if min(directions[i]@normal,-directions[i+1]@normal)<=1e-8:return None
        normals.append(normal)
    if geometry=='cylinder' and visibility is None and any(not segment_in_wall(a,b,outer,outer-thickness) for a,b in zip(points[1:-1],points[2:])):return None
    residuals=[]
    for i,n in enumerate([entry,*normals]):
        a,b=directions[i:i+2]
        residuals.append(float(np.linalg.norm((a-(a@n)*n)/speeds[i]-(b-(b@n)*n)/speeds[i+1])))
    if max(residuals)>1e-8:return None
    try:stationary_factor(h)
    except ValueError:return None
    record=dict(points_mm=points.tolist(),directions=directions.tolist(),lengths_mm=length.tolist(),
        inward_normal=entry.tolist(),reflection_normals=[n.tolist() for n in normals],
        modes=['P',*modes],velocities_m_s=(speeds*1000).tolist(),time_us=float(time),
        incidence_deg=math.degrees(math.acos(np.clip(directions[0]@entry,-1,1))),
        travel_time_hessian_s_per_m2=h.tolist(),snell_residuals_us_per_mm=residuals,
        stationarity_residual_us_per_mm=float(np.linalg.norm(g)),reflections=len(modes)-1,
        scope='ALTERNATING_MAIN_WALL_RADIATIVE_RAY_NO_JUNCTION_NO_SURFACE_WAVES',search_exhaustive=False)
    return record if visibility is None or visibility(record) else None


def solve_paths_batch(steel,wedge,source_mm,targets_mm,modes,*,geometry='cylinder',outer_radius_mm=200.,thickness_mm=20.,visibility=None):
    """Five-seed vectorised stationary search for one specified mode sequence."""
    source=np.asarray(source_mm,float);targets=np.asarray(targets_mm,float);modes=tuple(modes)
    if source.shape!=(3,) or not np.isfinite(source).all() or targets.ndim!=2 or targets.shape[1]!=3 or not len(targets) or not np.isfinite(targets).all():raise ValueError('Finite source and nonempty target 3-vectors required')
    if geometry not in ('plane','cylinder') or len(modes) not in (2,3,4) or any(m not in ('P','T') for m in modes):raise ValueError('Two to four P/T steel legs required')
    outer=float(outer_radius_mm);thickness=float(thickness_mm);count=len(modes)
    if not 0<thickness<outer or not math.isfinite(outer):raise ValueError('Invalid wall dimensions')
    if geometry=='cylinder':
        r=np.linalg.norm(targets[:,:2],axis=1)
        if np.linalg.norm(source[:2])<=outer or np.any(r<=outer-thickness) or (visibility is None and np.any(r>=outer)):raise ValueError('Source outside cylinder and targets inside steel required')
        start=np.broadcast_to([outer*math.atan2(source[1],source[0]),source[2]],(len(targets),2)).copy()
        angle=np.arctan2(targets[:,1],targets[:,0]);da=(angle-start[:,0]/outer+np.pi)%(2*np.pi)-np.pi
        end=start+np.column_stack((outer*da,targets[:,2]-source[2]))
    else:
        if not source[2]<0 or np.any(targets[:,2]<=0) or np.any(targets[:,2]>=thickness):raise ValueError('Plane source z<0 and targets within slab required')
        start=np.broadcast_to(source[:2],(len(targets),2));end=targets[:,:2]
    seeds=[]
    for f in (0.,.2,.5,.8,1.):
        coordinates=[]
        for i in range(count):
            fraction=f if i==0 else i/count
            uv=start+(end-start)*fraction
            if geometry=='cylinder':uv=uv.copy();uv[:,0]*=(outer-thickness if i%2 else outer)/outer
            coordinates.append(uv)
        seeds.append(np.concatenate(coordinates,axis=1))
    parameters=np.stack(seeds,axis=1).reshape(-1,2*count);repeated=np.repeat(targets,5,axis=0)
    speeds=np.array([wedge.longitudinal,*[steel.speed(m) for m in modes]])/1000
    done=np.zeros(len(parameters),bool);failed=done.copy()
    for iteration in range(80):
        indices=np.flatnonzero(~done&~failed)
        if not len(indices):break
        try:_,_,g,h=terms(parameters[indices],source,repeated[indices],speeds,geometry,outer,thickness)
        except ValueError:failed[indices]=True;break
        residual=np.linalg.norm(g,axis=1);converged=residual<1e-12;done[indices[converged]]=True
        indices=indices[~converged];g=g[~converged];h=h[~converged];residual=residual[~converged]
        if not len(indices):continue
        eigen=np.linalg.eigvalsh(h);valid=np.min(abs(eigen),axis=1)>1e-12*np.max(abs(eigen),axis=1)
        failed[indices[~valid]]=True;indices=indices[valid];g=g[valid];h=h[valid];residual=residual[valid]
        if not len(indices):continue
        step=np.linalg.solve(h,-g[:,:,None])[:,:,0]
        step*=np.minimum(1,outer*.2/np.maximum(np.linalg.norm(step,axis=1),1e-300))[:,None]
        accepted=np.zeros(len(indices),bool)
        for power in range(20):
            pending=np.flatnonzero(~accepted)
            if not len(pending):break
            trial=parameters[indices[pending]]+step[pending]*2.**(-power)
            try:new=terms(trial,source,repeated[indices[pending]],speeds,geometry,outer,thickness)
            except ValueError:continue
            improve=np.linalg.norm(new[2],axis=1)<residual[pending];chosen=pending[improve]
            parameters[indices[chosen]]=trial[improve];accepted[chosen]=True
        failed[indices[~accepted]]=True
    results=[[] for _ in targets]
    for index in np.flatnonzero(done):
        points,time,g,h=terms(parameters[index:index+1],source,repeated[index:index+1],speeds,geometry,outer,thickness)
        record=_record(points[0],time[0],g[0],h[0],speeds,modes,geometry,outer,thickness,visibility)
        if record and not any(np.linalg.norm(np.array(p['points_mm'])-points[0])<1e-5 for p in results[index//5]):results[index//5].append(record)
    return [sorted(paths,key=lambda p:p['time_us']) for paths in results]


def green(wedge,steel,path,frequency_hz,*,reverse=False):
    """Global elastic polarization transport and full stationary spreading.

    Reverse transport independently solves steel->wedge transmission and all
    reversed free reflections; it does not transpose the forward result.
    """
    if not math.isfinite(frequency_hz) or frequency_hz<=0:raise ValueError('Positive frequency required')
    modes=path['modes'][1:];speeds=np.array([wedge.longitudinal,*[steel.speed(m) for m in modes]])
    if not np.allclose(speeds,path['velocities_m_s'],rtol=1e-12,atol=0):raise ValueError('Path/material velocities disagree')
    directions=np.array(path['directions']);n=np.array(path['inward_normal']);normals=np.array(path['reflection_normals'])
    spreading,phase,signature=stationary_factor(path['travel_time_hessian_s_per_m2'])
    d1,d2=directions[:2];ci=d1@n;ct=d2@n;tangent=d1-ci*n
    if np.linalg.norm(tangent)<1e-12:
        axis=np.eye(3)[np.argmin(abs(n))];tangent=axis-n*(axis@n)
    tangent/=np.linalg.norm(tangent)
    if not reverse:
        vector=d2 if modes[0]=='P' else ct*tangent-(d2@tangent)*n
        channel=solve(wedge,'P',path['incidence_deg'],steel,frequency_hz)['channels']['T_P' if modes[0]=='P' else 'T_SV']
        matrix=np.eye(3);cosines=[ct]
        for i,nr in enumerate(normals):
            matrix=reflection_dyad(steel,directions[i+1],directions[i+2],nr,modes[i],modes[i+1],frequency_hz)@matrix
            cosines.append(-directions[i+2]@nr)
        dyad=np.outer(matrix@vector,d1);density=wedge.density;first_speed=speeds[0];remaining=speeds[1:]
    else:
        incident=-d2;outgoing=-d1;normal=-n;ci_reverse=incident@normal;co_reverse=outgoing@normal
        tangent=incident-ci_reverse*normal
        if np.linalg.norm(tangent)<1e-12:
            axis=np.eye(3)[np.argmin(abs(normal))];tangent=axis-normal*(axis@normal)
        tangent/=np.linalg.norm(tangent)
        vector=incident if modes[0]=='P' else ci_reverse*tangent-(incident@tangent)*normal
        channel=solve(steel,'P' if modes[0]=='P' else 'SV',math.degrees(math.acos(np.clip(ci_reverse,-1,1))),wedge,frequency_hz)['channels']['T_P']
        matrix=np.eye(3);cosines=[co_reverse]
        for i in range(len(normals)-1,-1,-1):
            matrix=reflection_dyad(steel,-directions[i+2],-directions[i+1],normals[i],modes[i+1],modes[i],frequency_hz)@matrix
            cosines.append(directions[i+1]@normals[i])
        dyad=np.outer(outgoing,vector)@matrix;density=steel.density;first_speed=speeds[-1];remaining=speeds[-2::-1]
    if channel['evanescent'] or min(cosines)<=1e-8:raise ValueError('Propagating non-grazing transmission required')
    lengths=np.array(path['lengths_mm'])*.001
    amplitude=complex(channel['real'],channel['imag'])*np.prod(cosines)*spreading/(4*np.pi*density*first_speed**2*np.prod(remaining)*np.prod(lengths))
    return dict(displacement_per_force_m_N=amplitude*phase*dyad*np.exp(2j*np.pi*frequency_hz*path['time_us']*1e-6),
        minimum_leg_wavelengths=float(np.min(lengths*frequency_hz/speeds)),stationary_signature=signature)
