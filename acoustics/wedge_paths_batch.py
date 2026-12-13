"""Vectorized Fermat search, preserving the scalar cylinder seeds and checks.
No ray interpolation, change of Snell law or reduction of frequency/surface basis.
Targets with incomplete seed convergence fall back to the scalar reference.
"""
import math
import numpy as np
from .wedge_paths import cylinder_paths,_point,_record
from .reflected_paths import segment_in_wall


def _terms(parameters,source,targets,radius,c1,c2):
    angle=parameters[:,0]/radius;sn=np.sin(angle);cs=np.cos(angle)
    q=np.stack((radius*cs,radius*sn,parameters[:,1]),axis=1)
    gradient_xyz=np.zeros_like(q);time=np.zeros(len(q));h00=np.zeros(len(q));h01=np.zeros(len(q));h11=np.zeros(len(q))
    for endpoint,speed in ((source, c1),(targets,c2)):
        delta=q-endpoint;length=np.linalg.norm(delta,axis=1)
        if np.any(length<1e-7):raise ValueError('Degenerate refraction leg')
        d=delta/length[:,None];gradient_xyz+=d/speed;time+=length/speed
        tangent=-sn*d[:,0]+cs*d[:,1];axial=d[:,2];factor=1/(speed*length)
        h00+=(1-tangent*tangent)*factor;h01-=tangent*axial*factor;h11+=(1-axial*axial)*factor
    h00-=(cs*gradient_xyz[:,0]+sn*gradient_xyz[:,1])/radius
    gradient=np.stack((-sn*gradient_xyz[:,0]+cs*gradient_xyz[:,1],gradient_xyz[:,2]),axis=1)
    hessian=np.stack((h00,h01,h01,h11),axis=1).reshape(-1,2,2)
    return q,time,gradient,hessian


def cylinder_paths_batch(steel,source_mm,targets_mm,wedge_longitudinal_m_s,mode='T',outer_radius_mm=200.,thickness_mm=20.,frequency_hz=4e6,visibility=None):
    source=_point(source_mm);targets=np.asarray(targets_mm,float)
    if targets.ndim!=2 or targets.shape[1]!=3 or not len(targets) or not np.isfinite(targets).all():raise ValueError('Finite nonempty target array required')
    radius=outer_radius_mm;inner=radius-thickness_mm
    if mode not in ('P','T') or not all(math.isfinite(v) and v>0 for v in (radius,thickness_mm,wedge_longitudinal_m_s,frequency_hz)) or inner<=0:raise ValueError('Invalid refraction controls')
    if np.linalg.norm(source[:2])<=radius or np.any(np.linalg.norm(targets[:,:2],axis=1)<=inner) or (visibility is None and np.any(np.linalg.norm(targets[:,:2],axis=1)>=radius)):raise ValueError('Source outside cylinder and targets in steel wall required')
    c1=wedge_longitudinal_m_s/1000;c2=(steel.longitudinal if mode=='P' else steel.shear)/1000
    a1=math.atan2(source[1],source[0]);a2=np.arctan2(targets[:,1],targets[:,0]);delta=(a2-a1+np.pi)%(2*np.pi)-np.pi
    visible=math.acos(radius/np.linalg.norm(source[:2]))
    angles=a1+np.clip(delta[:,None]*np.array([0,.25,.5,.75,1.]),-.9*visible,.9*visible)
    parameters=np.stack((radius*angles,np.broadcast_to((source[2]+targets[:,2,None])/2,angles.shape)),axis=-1).reshape(-1,2)
    repeated=np.repeat(targets,5,axis=0);done=np.zeros(len(parameters),bool);failed=np.zeros(len(parameters),bool);iterations=np.zeros(len(parameters),int)
    for iteration in range(80):
        indices=np.flatnonzero(~done&~failed)
        if not len(indices):break
        try:q,time,gradient,hessian=_terms(parameters[indices],source,repeated[indices],radius,c1,c2)
        except ValueError:
            failed[indices]=True;break
        residual=np.linalg.norm(gradient,axis=1);converged=residual<1e-10
        done[indices[converged]]=True;iterations[indices]=iteration+1
        keep=~converged;indices=indices[keep];gradient=gradient[keep];hessian=hessian[keep];residual=residual[keep]
        if not len(indices):continue
        determinant=hessian[:,0,0]*hessian[:,1,1]-hessian[:,0,1]**2
        valid=np.isfinite(determinant)&(abs(determinant)>1e-25)
        failed[indices[~valid]]=True;indices=indices[valid];gradient=gradient[valid];hessian=hessian[valid];residual=residual[valid];determinant=determinant[valid]
        if not len(indices):continue
        step=np.stack((-gradient[:,0]*hessian[:,1,1]+gradient[:,1]*hessian[:,0,1],
                       -gradient[:,1]*hessian[:,0,0]+gradient[:,0]*hessian[:,0,1]),axis=1)/determinant[:,None]
        norm=np.linalg.norm(step,axis=1);step*=np.minimum(1,radius*.2/np.maximum(norm,1e-300))[:,None]
        accepted=np.zeros(len(indices),bool)
        for power in range(20):
            pending=np.flatnonzero(~accepted)
            if not len(pending):break
            trial=parameters[indices[pending]]+step[pending]*2.**(-power)
            try:new=_terms(trial,source,repeated[indices[pending]],radius,c1,c2)
            except ValueError:break
            improve=np.linalg.norm(new[2],axis=1)<residual[pending]
            chosen=pending[improve];parameters[indices[chosen]]=trial[improve];accepted[chosen]=True
        failed[indices[~accepted]]=True
    results=[]
    for target_index,target in enumerate(targets):
        rows=np.arange(target_index*5,target_index*5+5)
        if not done[rows].all():
            results.append(cylinder_paths(steel,source,target,wedge_longitudinal_m_s,mode,radius,thickness_mm,frequency_hz,visibility=visibility));continue
        q,time,gradient,hessian=_terms(parameters[rows],source,repeated[rows],radius,c1,c2)
        paths=[]
        for i,entry in enumerate(q):
            inward=-np.r_[entry[:2]/radius,0.]
            if (entry-source)@inward<=0 or (target-entry)@inward<=0 or (visibility is None and not segment_in_wall(entry,target,radius,inner)):continue
            if any(np.linalg.norm(entry-np.array(p['entry_mm']))<1e-5 for p in paths):continue
            record=_record(source,target,entry,inward,wedge_longitudinal_m_s,c2*1000,mode,steel,frequency_hz,None)
            if record['snell_residual_us_per_mm']>1e-8:continue
            record.update(contact_geometry='CYLINDER_OUTER_WALL',stationarity_residual_us_per_mm=float(np.linalg.norm(gradient[i])),iterations=int(iterations[rows[i]]),travel_time_hessian_s_per_m2=hessian[i].tolist())
            if visibility is not None and not visibility(record):continue
            paths.append(record)
        results.append(sorted(paths,key=lambda r:r['time_us']))
    return results
