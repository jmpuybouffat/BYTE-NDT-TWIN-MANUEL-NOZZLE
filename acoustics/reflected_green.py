"""Radiative Green dyads for one free-surface reflection, exp(-i omega t).

Local plane elastic coefficients are transported in global polarization bases.
Geometrical spreading and the stationary-phase index come from the surface
travel-time Hessian. This is a high-frequency ray field, not a complete bounded
elastic Green function: grazing rays, caustics and surface waves are excluded.
"""
import math
import numpy as np
from .elastic_interface import solve
from .reflected_paths import stationary_terms


def reflection_dyad(solid, direction_in, direction_out, normal, mode_in, mode_out,
                    frequency_hz):
    """Map incident displacement to the reflected P or full transverse field.

    The normal points out of the solid. T includes both SV and SH: dropping SH
    would give an incorrect field when consecutive incidence planes differ.
    """
    if mode_in not in ('P','T') or mode_out not in ('P','T'):
        raise ValueError('P/T reflection modes required')
    di,do,n=[np.asarray(v,float) for v in (direction_in,direction_out,normal)]
    if any(v.shape!=(3,) or not np.isfinite(v).all() or not np.isclose(v@v,1,rtol=0,atol=1e-10) for v in (di,do,n)):
        raise ValueError('Finite unit directions and normal required')
    ci=float(di@n);co=-float(do@n)
    if min(ci,co)<=1e-8:raise ValueError('Non-grazing incident/reflected directions required')
    ca=solid.speed(mode_in);cb=solid.speed(mode_out)
    if np.linalg.norm((di-ci*n)/ca-(do+co*n)/cb)>1e-10:
        raise ValueError('Directions do not satisfy reflection Snell law')
    tangent=di-ci*n
    if np.linalg.norm(tangent)<1e-12:
        axis=np.eye(3)[np.argmin(abs(n))];tangent=axis-n*(axis@n)
    tangent/=np.linalg.norm(tangent)
    sh=np.cross(n,tangent)
    sv_in=ci*tangent-float(di@tangent)*n
    sv_out=-co*tangent-float(do@tangent)*n
    angle=math.degrees(math.acos(np.clip(ci,-1,1)))
    interface=solve(solid,'P' if mode_in=='P' else 'SV',angle,frequency_hz=frequency_hz)
    selected=interface['channels']['R_P' if mode_out=='P' else 'R_SV']
    if selected['evanescent']:raise ValueError('Propagating reflected ray required')
    coefficient=complex(selected['real'],selected['imag'])
    incoming=di if mode_in=='P' else sv_in
    outgoing=do if mode_out=='P' else sv_out
    dyad=coefficient*np.outer(outgoing,incoming)
    if mode_in==mode_out=='T':
        channel=solve(solid,'SH',angle,frequency_hz=frequency_hz)['channels']['R_SH']
        dyad+=complex(channel['real'],channel['imag'])*np.outer(sh,sh)
    return dyad


def stationary_factor(hessian):
    """Return 1/sqrt(|det H|) and the phase of surface propagation kernels.

    Each surface contributes -i and two stationary integration coordinates.
    Positive Hessians give phase +1. Non-minimal isolated rays retain their
    stationary-phase index. Near-singular Hessians require a uniform model.
    """
    h=np.asarray(hessian,float)
    if h.ndim!=2 or h.shape[0]!=h.shape[1] or len(h) not in (2,4,6,8) or not np.isfinite(h).all() or not np.allclose(h,h.T,rtol=1e-10,atol=1e-12):
        raise ValueError('Symmetric finite 2D/4D/6D/8D surface Hessian required')
    eig=np.linalg.eigvalsh(h)
    if min(abs(eig))<=max(abs(eig))*1e-9:raise ValueError('Caustic/ill-conditioned ray: uniform field required')
    signature=int(np.sum(eig>0)-np.sum(eig<0))
    phase=(-1j)**(len(h)//2)*np.exp(.25j*np.pi*signature)
    return float(1/np.sqrt(abs(np.prod(eig)))),complex(phase),signature


def reflected_green(solid,path,frequency_hz):
    """One reflected point-force field in a homogeneous cylindrical steel wall.

    A geometrical path from reflected_paths.solve_paths is required. No wedge,
    crack, wall reverberation series or electrical calibration is inferred.
    """
    if not math.isfinite(frequency_hz) or frequency_hz<=0:raise ValueError('Positive frequency required')
    source,target,q=[np.array(path[k],float) for k in ('source_mm','target_mm','reflection_mm')]
    mi,mo=path['modes'];ca=solid.speed(mi);cb=solid.speed(mo)
    radius=float(np.linalg.norm(q[:2]));parameters=[radius*math.atan2(q[1],q[0]),q[2]]
    _,time,gradient,h=stationary_terms(parameters,source,target,radius,ca/1000,cb/1000)
    if np.linalg.norm(gradient)>1e-8:raise ValueError('Stationary reflection path required')
    spreading,phase,signature=stationary_factor(h)
    d1,d2=np.array(path['directions']);n=np.array(path['normal'])
    mapping=reflection_dyad(solid,d1,d2,n,mi,mo,frequency_hz)
    l1,l2=np.array(path['lengths_mm'])*.001
    amplitude=(-d2@n)*spreading/(4*np.pi*solid.density*ca**2*cb*l1*l2)
    dyad=amplitude*phase*mapping*np.exp(2j*np.pi*frequency_hz*time*1e-6)
    return dict(displacement_per_force_m_N=dyad,stationary_signature=signature,
                minimum_leg_wavelengths=float(min(l1*frequency_hz/ca,l2*frequency_hz/cb)),
                scope='SINGLE_FREE_WALL_REFLECTION_RADIATIVE_GREEN_NO_WEDGE_NO_CRACK_NO_SURFACE_WAVES')
