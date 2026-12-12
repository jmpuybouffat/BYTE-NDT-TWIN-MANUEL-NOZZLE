"""Planar crack displacement-jump/traction symbol in 3D isotropic elasticity.

SI units, exp(-i omega t); jump is upper minus lower displacement and traction
is stress on the fixed +z normal. The plane is infinite; this is the operator
needed by a finite-crack integral equation, not that equation's solution.
"""
import numpy as np


def symbol(solid, frequency_hz, tangential_wavevectors):
    """Return (...,3,3) traction/jump matrices (Pa/m).

    Outgoing/decaying P, SV and SH branches. Exact grazing branch points are
    excluded; a finite-crack quadrature must resolve them on separate intervals.
    """
    q=np.asarray(tangential_wavevectors,float)
    if q.shape[-1:]!=(2,) or not np.isfinite(q).all():
        raise ValueError('Finite tangential wavevectors with last dimension 2 required')
    if not np.isfinite(frequency_hz) or frequency_hz<=0:
        raise ValueError('Positive finite frequency required')
    omega=2*np.pi*frequency_hz;kT=omega/solid.shear;xi=solid.shear/solid.longitudinal
    radius=np.linalg.norm(q,axis=-1);beta=radius/kT
    sp=np.sqrt((beta**2-xi**2).astype(complex)).conj()
    st=np.sqrt((beta**2-1).astype(complex)).conj()
    if np.any(abs(sp)<1e-13) or np.any(abs(st)<1e-13):
        raise ValueError('Resolve grazing branch points by split quadrature')
    rayleigh=-(beta**2-.5)**2+beta**2*sp*st
    # Rationalized secular polynomial avoids cancellation of O(beta**4)
    # terms in the quasi-static, large tangential-wavenumber regime.
    large=beta>2
    u=beta[large]**2
    rayleigh=np.asarray(rayleigh)
    rayleigh[large]=(((1-xi**2)*u+(xi**2-1.5))*u*u+.5*u-.0625)/(u*sp[large]*st[large]+(u-.5)**2)
    mu=solid.density*solid.shear**2
    parallel=-2*mu*kT*rayleigh/st
    normal=-2*mu*kT*rayleigh/sp
    transverse=-.5*mu*kT*st
    direction=np.divide(q,radius[...,None],out=np.zeros_like(q),where=radius[...,None]>0)
    result=np.zeros(q.shape[:-1]+(3,3),complex)
    result[...,:2,:2]=transverse[...,None,None]*np.eye(2)+(parallel-transverse)[...,None,None]*direction[..., :,None]*direction[...,None,:]
    result[...,2,2]=normal
    return result
