"""Elastic scattering by an infinite traction-free circular cylindrical cavity.
Exact 2D P/SV partial-wave boundary solution; finite series numerically truncated.
Unit incident displacement plane wave along +X, exp(-i omega t).
P outgoing polarization is radial; SV outgoing polarization is +e_theta.
Far field u ~ f(theta) exp(i k r) / sqrt(r_mm); f has units sqrt(mm).
No finite SDH ends, grain background, attenuation, probe or electronics.
"""
import math
import numpy as np
from scipy.special import jv, jvp, hankel1, hankel2, h1vp, h2vp


def traction_matrix(n,xp,xs,kind):
    if kind=='regular':p,s,dp,ds=jv(n,xp),jv(n,xs),jvp(n,xp),jvp(n,xs)
    elif kind=='outgoing':p,s,dp,ds=hankel1(n,xp),hankel1(n,xs),h1vp(n,xp),h1vp(n,xs)
    elif kind=='incoming':p,s,dp,ds=hankel2(n,xp),hankel2(n,xs),h2vp(n,xp),h2vp(n,xs)
    else:raise ValueError('Unknown cylindrical wave type')
    # Tractions divided by mu/a². u=grad(phi)+curl(psi e_z).
    return np.array([[(2*n*n-xs*xs)*p-2*xp*dp,2j*n*(xs*ds-s)],
                     [2j*n*(xp*dp-p),(xs*xs-2*n*n)*s+2*xs*ds]],complex)


def scaled_solve(matrix,rhs):
    scales=np.linalg.norm(matrix,axis=0)
    if np.any(scales==0) or not np.isfinite(scales).all():raise ValueError('Unsupported modal conditioning')
    result=np.linalg.solve(matrix/scales,rhs)
    return result/scales[:,None] if result.ndim==2 else result/scales


def modal_solution(solid,radius_mm,frequency_hz,incident_mode='P',terms=None):
    if not math.isfinite(radius_mm) or radius_mm<=0 or not math.isfinite(frequency_hz) or frequency_hz<=0:raise ValueError('Positive finite radius and frequency required')
    if incident_mode not in ('P','SV'):raise ValueError('Incident mode must be P or SV')
    kp=2*math.pi*frequency_hz/(1000*solid.longitudinal);ks=2*math.pi*frequency_hz/(1000*solid.shear)
    xp,xs=kp*radius_mm,ks*radius_mm
    count=math.ceil(max(xp,xs)+15) if terms is None else terms
    if not isinstance(count,int) or not 1<=count<=300 or max(xp,xs)>200 or min(xp,xs)<1e-3:raise ValueError('Unsupported partial-wave range')
    modes=[]
    for n in range(-count,count+1):
        incident=np.zeros(2,complex)
        incident[0 if incident_mode=='P' else 1]=(1j**n)/(1j*kp) if incident_mode=='P' else -(1j**n)/(1j*ks)
        outgoing=traction_matrix(n,xp,xs,'outgoing');regular=traction_matrix(n,xp,xs,'regular')
        rhs=-regular@incident
        scattered=scaled_solve(outgoing,rhs)
        relative=np.linalg.norm(outgoing@scattered-rhs)/max(np.linalg.norm(rhs),1e-300)
        modes.append(dict(n=n,potential_P=complex(scattered[0]),potential_SV=complex(scattered[1]),boundary_residual=float(relative)))
    return dict(radius_mm=radius_mm,frequency_hz=frequency_hz,incident_mode=incident_mode,kp_per_mm=kp,ks_per_mm=ks,terms=count,modes=modes)


def far_field(solution,angles_deg):
    theta=np.radians(np.asarray(angles_deg,float))
    if not np.isfinite(theta).all():raise ValueError('Finite observation angles required')
    p=np.zeros(theta.shape,complex);s=np.zeros(theta.shape,complex)
    for row in solution['modes']:
        phase=np.exp(1j*row['n']*(theta-math.pi/2))
        p+=row['potential_P']*phase;s+=row['potential_SV']*phase
    common=np.exp(-1j*math.pi/4)
    p*=1j*math.sqrt(2*solution['kp_per_mm']/math.pi)*common
    s*=-1j*math.sqrt(2*solution['ks_per_mm']/math.pi)*common
    return dict(P=p,SV=s,amplitude_unit='sqrt(mm)',radial_law='f(theta)*exp(i*k*r_mm)/sqrt(r_mm)')


def cylindrical_s_matrix(solid,radius_mm,frequency_hz,n):
    xp=2*math.pi*frequency_hz*radius_mm/(1000*solid.longitudinal)
    xs=2*math.pi*frequency_hz*radius_mm/(1000*solid.shear)
    return scaled_solve(traction_matrix(n,xp,xs,'outgoing'),-traction_matrix(n,xp,xs,'incoming'))


def displacement(solution,points_mm):
    """Incident + scattered relative Cartesian displacement outside the cavity."""
    points=np.asarray(points_mm,float)
    if points.ndim!=2 or points.shape[1]!=2 or not np.isfinite(points).all():raise ValueError('Finite XY points required')
    radius=np.linalg.norm(points,axis=1)
    if np.any(radius<solution['radius_mm']*(1-1e-4)):raise ValueError('Displacement requested inside cavity')
    theta=np.arctan2(points[:,1],points[:,0]);kp=solution['kp_per_mm'];ks=solution['ks_per_mm']
    ur=np.zeros(len(points),complex);ut=np.zeros(len(points),complex)
    for row in solution['modes']:
        n=row['n'];p=row['potential_P'];s=row['potential_SV'];phase=np.exp(1j*n*theta)
        hp=hankel1(n,kp*radius);hs=hankel1(n,ks*radius)
        ur+=(kp*p*h1vp(n,kp*radius)+1j*n*s*hs/radius)*phase
        ut+=(1j*n*p*hp/radius-ks*s*h1vp(n,ks*radius))*phase
    out=np.column_stack((ur*np.cos(theta)-ut*np.sin(theta),ur*np.sin(theta)+ut*np.cos(theta)))
    if solution['incident_mode']=='P':out[:,0]+=np.exp(1j*kp*points[:,0])
    else:out[:,1]+=np.exp(1j*ks*points[:,0])
    return out


def pulse_echo_per_length(solution):
    """Same-mode 3D far-field amplitude divided by SDH length (dimensionless).

    Obtained from the stationary-phase axial line integral of the cylindrical
    far field. Does not include finite ends or beam variation along the hole.
    """
    mode=solution['incident_mode'];k=solution['kp_per_mm'] if mode=='P' else solution['ks_per_mm']
    value=far_field(solution,[180])[mode][0]
    return complex(value*np.sqrt(k/(2*math.pi))*np.exp(-1j*math.pi/4))
