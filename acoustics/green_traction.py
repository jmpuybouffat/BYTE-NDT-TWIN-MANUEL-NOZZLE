"""Exact homogeneous 3D point-force Green gradient and traction, SI output.

Includes near fields and both elastic wave speeds; no far-field truncation.
Coordinates in mm, exp(-i omega t). Source/receiver are effective internal
mechanical forces, not a calibrated piezoelectric probe or wedge.
"""
import math
import numpy as np


def direct_gradient(solid,source_mm,targets_mm,frequency_hz):
    """Return dG_ij/dx_l, shape (targets,3,3,3), units 1/N."""
    source=np.asarray(source_mm,float);targets=np.asarray(targets_mm,float)
    if source.shape!=(3,) or targets.ndim!=2 or targets.shape[1]!=3 or not np.isfinite(source).all() or not np.isfinite(targets).all():
        raise ValueError('Finite source (3,) and targets (count,3) required')
    if not math.isfinite(frequency_hz) or frequency_hz<0:raise ValueError('Nonnegative finite frequency required')
    delta=(targets-source)*.001;r=np.linalg.norm(delta,axis=1)
    if np.any(r<1e-10):raise ValueError('Singular Green point')
    d=delta/r[:,None];eye=np.eye(3)
    ddd=np.einsum('pi,pj,pl->pijl',d,d,d)
    one=np.einsum('ij,pl->pijl',eye,d)
    two=np.einsum('il,pj->pijl',eye,d)+np.einsum('jl,pi->pijl',eye,d)
    rho=solid.density;ct=solid.shear;cp=solid.longitudinal
    if frequency_hz==0:
        a=(1/ct**2+1/cp**2)/(8*np.pi*rho);b=(1/ct**2-1/cp**2)/(8*np.pi*rho)
        return (-a*one+b*(two-3*ddd))/r[:,None,None,None]**2
    omega=2*np.pi*frequency_hz;kt=omega/ct;kp=omega/cp
    gt=np.exp(1j*kt*r)/(4*np.pi*r);gp=np.exp(1j*kp*r)/(4*np.pi*r)
    result=gt[:,None,None,None]*(1j*kt-1/r)[:,None,None,None]*one/(rho*ct**2)
    small=kt*r<.05
    if np.any(small):
        rs=r[small];correction=np.zeros_like(result[small])
        for n in range(2,15):
            value=(1j**n)*omega**(n-2)*rs**(n-4)*(ct**(-n)-cp**(-n))/(4*np.pi*math.factorial(n)*rho)
            correction+=((n-1)*(n-3)*value)[:,None,None,None]*(one[small]+two[small]+(n-5)*ddd[small])
        result[small]+=correction
    large=~small
    if np.any(large):
        rl=r[large]
        def derivatives(g,k):
            first=g*(1j*k-1/rl)
            second=g*(-k*k-2j*k/rl+2/rl**2)
            third=g*(-1j*k**3+3*k*k/rl+6j*k/rl**2-6/rl**3)
            return first,second,third
        t=derivatives(gt[large],kt);p=derivatives(gp[large],kp)
        first,second,third=[a-b for a,b in zip(t,p)]
        a=third-3*second/rl+3*first/rl**2;b=second/rl-first/rl**2
        result[large]+=(a[:,None,None,None]*ddd[large]+b[:,None,None,None]*(one[large]+two[large]))/(rho*omega**2)
    return result


def direct_traction(solid,source_mm,targets_mm,polarization,normal,frequency_hz):
    """Stress on fixed normal per unit force, (targets,3), units Pa/N."""
    pol=np.asarray(polarization,float);normal=np.asarray(normal,float)
    if pol.shape!=(3,) or normal.shape!=(3,) or not np.isfinite([pol,normal]).all() or not np.isclose(np.linalg.norm(normal),1):
        raise ValueError('Finite force polarization and unit normal required')
    gradient=np.einsum('pijl,j->pil',direct_gradient(solid,source_mm,targets_mm,frequency_hz),pol)
    mu=solid.density*solid.shear**2;lam=solid.density*(solid.longitudinal**2-2*solid.shear**2)
    return lam*np.trace(gradient,axis1=1,axis2=2)[:,None]*normal+mu*np.einsum('pil,l->pi',gradient+gradient.transpose(0,2,1),normal)
