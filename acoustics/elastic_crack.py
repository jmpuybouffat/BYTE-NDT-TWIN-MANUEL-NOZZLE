"""Reciprocal elastic Kirchhoff approximation for a finite open planar crack.
Local traction-free half-space displacement estimates, including evanescent
converted surface fields; finite-surface phase integration gives diffraction.
Not an exact finite-crack/edge-tip solution, contact law, or multiple scattering.
Convention exp(-i omega t); SI displacement/traction, geometry inputs mm.
"""
import math
import numpy as np
try:
    from .elastic_interface import solve, wave
except ImportError:  # standalone research scripts
    from elastic_interface import solve, wave


def _unit(x):
    v=np.asarray(x,float)
    if v.shape!=(3,) or not np.isfinite(v).all() or np.linalg.norm(v)<1e-12:raise ValueError('Finite nonzero 3-vector required')
    return v/np.linalg.norm(v)


def traction_per_omega(solid,direction,displacement,normal,mode):
    """Plane-wave traction divided by i*omega, with fixed surface normal."""
    d,n=_unit(direction),_unit(normal);b=np.asarray(displacement,complex)
    c=solid.longitudinal if mode=='P' else solid.shear
    mu=solid.density*solid.shear**2;lam=solid.density*(solid.longitudinal**2-2*solid.shear**2)
    return (lam*np.dot(d,b)*n+mu*(np.dot(d,n)*b+np.dot(b,n)*d))/c


def local_opening(solid,mode,direction,displacement,normal):
    """Minus the approximate displacement jump for one incident plane mode.

    Use a fixed crack normal. Its illuminated face is selected from d.n.
    Evanescent converted modes contribute at the surface and must not be dropped.
    This is a local Kirchhoff opening estimate, not the finite-crack solution.
    """
    if mode not in ('P','T'):raise ValueError('Mode must be P or T')
    d,n=_unit(direction),_unit(normal);b=np.asarray(displacement,complex)
    if b.shape!=(3,) or not np.isfinite(b).all():raise ValueError('Finite displacement 3-vector required')
    if np.linalg.norm(b)==0:return np.zeros(3,complex)
    if mode=='P' and np.linalg.norm(b-np.dot(b,d)*d)>1e-8*np.linalg.norm(b):raise ValueError('P displacement must be longitudinal')
    if mode=='T' and abs(np.dot(b,d))>1e-8*np.linalg.norm(b):raise ValueError('T displacement must be transverse')
    signed=float(np.dot(d,n));sign=1 if signed>=0 else -1;outward=sign*n;cosine=abs(signed)
    if cosine<1e-7:raise ValueError('Grazing crack incidence requires an edge/uniform diffraction model')
    tangential=d-cosine*outward;sine=np.linalg.norm(tangential)
    if sine>1e-10:t=tangential/sine
    else:
        axis=np.eye(3)[np.argmin(abs(outward))];t=_unit(np.cross(axis,outward))
    sh=np.cross(outward,t);basis=np.column_stack((t,sh,outward))
    angle=math.degrees(math.atan2(sine,cosine));w=2*math.pi*4e6
    speed=solid.longitudinal if mode=='P' else solid.shear;kx=w*sine/speed
    channels=solve(solid,'P' if mode=='P' else 'SV',angle)['channels'];total=b.copy()
    inc=d if mode=='P' else cosine*t-sine*outward;amplitude=np.dot(b,inc)
    for key,local_mode in [('R_P','P'),('R_SV','SV')]:
        coefficient=complex(channels[key]['real'],channels[key]['imag'])
        polarization=wave(solid,local_mode,kx,w,-1)[0]
        total+=amplitude*coefficient*(basis@polarization)
    if mode=='T':total+=np.dot(b,sh)*sh  # reflected SH displacement, coefficient +1
    return sign*total


def rectangular_fourier(normal,axis,length_mm,width_mm,scattering_vector_per_m):
    n,u=_unit(normal),_unit(axis)
    if abs(np.dot(n,u))>1e-9:raise ValueError('Crack axis must lie in its plane')
    if not all(math.isfinite(x) and x>0 for x in (length_mm,width_mm)):raise ValueError('Positive dimensions required')
    v=np.cross(n,u);q=np.asarray(scattering_vector_per_m,float);length=length_mm*.001;width=width_mm*.001
    return length*width*np.sinc(np.dot(q,u)*length/(2*math.pi))*np.sinc(np.dot(q,v)*width/(2*math.pi))


def plane_wave_amplitude(solid,frequency_hz,incident_mode,incident_direction,incident_polarization,
                         outgoing_mode,outgoing_direction,receiver_polarization,
                         normal,axis,length_mm,width_mm):
    """Bistatic far-field displacement amplitude along chosen Rx axis, in mm.

    The negative sign converts minus-opening to physical displacement jump.
    Symmetrized local-opening/traction pairing enforces reciprocal force-port
    normalization. Not an exact crack solution away from PO validity regimes.
    """
    if not math.isfinite(frequency_hz) or frequency_hz<=0:raise ValueError('Positive frequency required')
    di,do=_unit(incident_direction),_unit(outgoing_direction);ei,er=_unit(incident_polarization),_unit(receiver_polarization)
    ci=solid.longitudinal if incident_mode=='P' else solid.shear;co=solid.longitudinal if outgoing_mode=='P' else solid.shear
    w=2*math.pi*frequency_hz
    oi=local_opening(solid,incident_mode,di,ei,normal)
    orx=local_opening(solid,outgoing_mode,-do,er,normal)
    ti=traction_per_omega(solid,di,ei,normal,incident_mode)
    tr=traction_per_omega(solid,-do,er,normal,outgoing_mode)
    pairing=.5*(np.dot(oi,tr)+np.dot(orx,ti))*1j*w
    area=rectangular_fourier(normal,axis,length_mm,width_mm,w*(di/ci-do/co))
    return complex(-1000*pairing*area/(4*math.pi*solid.density*co**2))


def rectangle_nodes(center_mm,normal,axis,length_mm,width_mm,counts=(16,8)):
    n,u=_unit(normal),_unit(axis)
    if abs(np.dot(n,u))>1e-9:raise ValueError('Crack axis must lie in its plane')
    if not all(isinstance(x,int) and 2<=x<=100 for x in counts):raise ValueError('Invalid quadrature counts')
    if not all(math.isfinite(x) and x>0 for x in (length_mm,width_mm)):raise ValueError('Positive dimensions required')
    v=np.cross(n,u);a,wa=np.polynomial.legendre.leggauss(counts[0]);b,wb=np.polynomial.legendre.leggauss(counts[1])
    center=np.asarray(center_mm,float)
    if center.shape!=(3,) or not np.isfinite(center).all():raise ValueError('Finite center required')
    points=np.array([center+x*length_mm/2*u+y*width_mm/2*v for x in a for y in b])
    weights=np.outer(wa,wb).ravel()*length_mm*width_mm*1e-6/4
    return points,weights
