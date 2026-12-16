"""Batched high-frequency wedge Green, same normalization as wedge_paths.

Plane bonded contact; longitudinal internal-force radiation in wedge, P/SV
in steel. No wedge edge echoes, near fields or electroacoustic calibration.
All coordinates mm, delays seconds, Green m/N. exp(-i omega t).
"""
import numpy as np


def states(solid, mode, tangential_slowness, direction):
    p=np.asarray(tangential_slowness,float)
    q=direction*np.sqrt((1/solid.speed(mode)**2-p*p).astype(complex))
    kv=np.stack((p,np.zeros_like(p),q),axis=-1)
    if mode=='P':e=kv*solid.longitudinal
    elif mode=='SV':e=np.stack((q,np.zeros_like(p),-p),axis=-1)*solid.shear
    else:e=np.broadcast_to([0.,1.,0.],kv.shape).astype(complex)
    mu=solid.density*solid.shear**2;lam=solid.density*(solid.longitudinal**2-2*solid.shear**2)
    tr=mu*(q[...,None]*e+kv*e[...,2,None]);tr[...,2]+=lam*np.sum(kv*e,axis=-1)
    return e,tr


def coefficients(first,second,mode,angle):
    """Displacement coefficients, including evanescent conversion branches."""
    p=np.sin(angle)/first.speed(mode);ei,ti=states(first,mode,p,1)
    modes=['SH'] if mode=='SH' else ['P','SV'];components=[1] if mode=='SH' else [0,2]
    reflected=[states(first,m,p,-1) for m in modes]
    scale=first.density*first.speed(mode)
    if second is None:
        mat=np.stack([t[...,components]/scale for e,t in reflected],axis=-1)
        rhs=-ti[...,components]/scale
        solved=np.linalg.solve(mat,rhs[...,None])[...,0]
    else:
        transmitted=[states(second,m,p,1) for m in modes]
        state=lambda e,t:np.concatenate((e[...,components],t[...,components]/scale),axis=-1)
        mat=np.stack([state(e,t) for e,t in reflected]+[-state(e,t) for e,t in transmitted],axis=-1)
        rhs=-state(ei,ti);solved=np.linalg.solve(mat,rhs[...,None])[...,0]
    return solved,reflected,ei,ti


def green(steel,wedge,sources,polarizations,targets,mode):
    """Vector displacement coefficients stripped of exp(i omega travel)."""
    sources=np.asarray(sources,float);targets=np.asarray(targets,float)
    if np.any(sources[:,2]>=0) or np.any(targets[:,2]<=0):raise ValueError('Wedge z<0, steel z>0 required')
    delta=targets[:,None,:2]-sources[None,:,:2];span=np.linalg.norm(delta,axis=-1)
    h1=-sources[None,:,2];h2=targets[:,None,2];c1=wedge.longitudinal;c2=steel.speed('P' if mode=='P' else 'SV')
    lo=np.zeros_like(span);hi=np.full_like(span,np.nextafter(min(1/c1,1/c2),0))
    for _ in range(60):
        p=(lo+hi)/2
        predicted=h1*p*c1/np.sqrt(1-(p*c1)**2)+h2*p*c2/np.sqrt(1-(p*c2)**2)
        lo=np.where(predicted<span,p,lo);hi=np.where(predicted<span,hi,p)
    p=(lo+hi)/2;cos1=np.sqrt(1-(p*c1)**2);cos2=np.sqrt(1-(p*c2)**2)
    tangent=np.divide(delta,span[...,None],out=np.zeros_like(delta),where=span[...,None]>0)
    tangent=np.where((span==0)[...,None],np.array([1.,0.]),tangent)
    d1=np.concatenate((tangent*(p*c1)[...,None],cos1[...,None]),axis=-1)
    d2=np.concatenate((tangent*(p*c2)[...,None],cos2[...,None]),axis=-1)
    l1=np.broadcast_to(h1,span.shape)*.001/cos1;l2=np.broadcast_to(h2,span.shape)*.001/cos2
    hessian=(np.eye(2)-d1[...,:2,None]*d1[...,None,:2])/(c1*l1)[...,None,None]+(np.eye(2)-d2[...,:2,None]*d2[...,None,:2])/(c2*l2)[...,None,None]
    coeff,_,_,_=coefficients(wedge,steel,'P',np.arcsin(p*c1))
    trans=coeff[...,2 if mode=='P' else 3]
    pol=d2 if mode=='P' else np.concatenate((tangent*cos2[...,None],-(p*c2)[...,None]),axis=-1)
    amp=trans*cos2/(4*np.pi*wedge.density*c1*c1*c2*l1*l2*np.sqrt(np.linalg.det(hessian)))
    amp*=np.sum(d1*np.asarray(polarizations)[None,:,:],axis=-1)
    return amp[...,None]*pol,l1/c1+l2/c2,d2


def boundary_fields(steel,second,direction,displacement,normal,mode):
    """Local plane-interface total displacement and traction/(i omega).

    Outward normal points from steel into air/PMMA. P/SV/SH decomposed in
    each local incidence plane. Reflection coefficients solve the actual
    traction/displacement boundary equations, rather than a scalar impedance.
    """
    normal=np.broadcast_to(normal[:,None,:],direction.shape)
    cosine=np.sum(direction*normal,axis=-1);lit=cosine>1e-8
    tangent=direction-cosine[...,None]*normal
    length=np.linalg.norm(tangent,axis=-1)
    fallback=np.cross(normal,np.array([0.,1.,0.]));fallback/=np.linalg.norm(fallback,axis=-1)[...,None]
    tangent=np.divide(tangent,length[...,None],out=fallback.copy(),where=length[...,None]>1e-10)
    sh=np.cross(normal,tangent)
    angle=np.arccos(np.clip(cosine,1e-8,1))
    total_u=np.zeros_like(displacement,complex);total_t=np.zeros_like(displacement,complex)
    mu=steel.density*steel.shear**2;lam=steel.density*(steel.longitudinal**2-2*steel.shear**2)
    speed=steel.speed('P' if mode=='P' else 'SV')
    incident_t=(mu*(cosine[...,None]*displacement+direction*np.sum(displacement*normal,axis=-1)[...,None])+lam*normal*np.sum(direction*displacement,axis=-1)[...,None])/speed
    for branch in (['P'] if mode=='P' else ['SV','SH']):
        co,ref,ei,ti=coefficients(steel,second,branch,angle)
        rotate=lambda e:e[...,0,None]*tangent+e[...,1,None]*sh+e[...,2,None]*normal
        amplitude=np.sum(displacement*rotate(ei),axis=-1)
        u=ei.copy();t=ti.copy()
        for k,(er,tr) in enumerate(ref):u+=co[...,k,None]*er;t+=co[...,k,None]*tr
        total_u+=amplitude[...,None]*rotate(u);total_t+=amplitude[...,None]*rotate(t)
    return (np.where(lit[...,None],v,0) for v in (displacement,incident_t,total_u,total_t))
