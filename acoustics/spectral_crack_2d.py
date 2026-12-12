"""Finite traction-free crack in 2D isotropic elastodynamics (P/SV).

Galerkin basis sqrt(1-(x/a)^2)*U_n(x/a) enforces the tip behaviour.
Fourier traction operator is split into an exactly integrated static part and
an integrable dynamic correction. Harmonic exp(-i*omega*t), outgoing exp(+ikr).
No summation of a second Kirchhoff or GTD response: edge interaction is solved.
This is invariant along the third direction, not a finite 3D rectangular flaw.
"""
from dataclasses import dataclass
import functools
import math
import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scipy.special import roots_legendre,jv,eval_chebyu

@functools.lru_cache(maxsize=24)
def _gauss(count):
    x,w=roots_legendre(count)
    x.flags.writeable=False;w.flags.writeable=False
    return x,w

def _interval(count,lo,hi):
    x,w=_gauss(count)
    return (x+1)*(hi-lo)/2+lo,w*(hi-lo)/2

def basis_transform(order,q,a):
    """Integral of basis_n(x)*exp(-i*q*x) dx; output (order,len(q))."""
    degrees=np.arange(order);z=np.atleast_1d(np.asarray(q,float))*a
    ratio=np.zeros((order,len(z)))
    nonzero=abs(z)>1e-14
    ratio[:,nonzero]=jv(degrees[:,None]+1,z[None,nonzero])/z[None,nonzero]
    ratio[0,~nonzero]=.5
    return a*np.pi*(degrees[:,None]+1)*ratio*((-1j)**degrees[:,None])


def traction_symbols(beta,solid):
    """Traction/jump Fourier symbols divided by (-2*mu*kT).

    Output order: in-plane tangential, normal. beta=q/kT >= 0.
    At q=0 this gives t=i*omega*rho*c/2 times the opening.
    At high q the static limit is -mu*(1-xi²)*abs(q).
    """
    beta=np.asarray(beta,float);xi=solid.shear/solid.longitudinal
    if np.any(beta<0) or not np.isfinite(beta).all():raise ValueError('Nonnegative finite beta required')
    sp=np.sqrt((beta*beta-xi*xi).astype(complex)).conj()
    ss=np.sqrt((beta*beta-1).astype(complex)).conj()
    if np.any(abs(sp)<1e-14) or np.any(abs(ss)<1e-14):raise ValueError('Use branch-resolved quadrature, not exact branch endpoints')
    secular=-(beta*beta-.5)**2+beta*beta*sp*ss
    return secular/ss,secular/sp

@dataclass(frozen=True)
class Crack:
    solid: object
    length_mm: float
    frequency_hz: float
    order: int
    cutoff: float
    a: float
    kT: float
    beta: object
    weights: object
    correction: object
    transforms: object
    matrices: object
    factors: object

@dataclass(frozen=True)
class Solution:
    crack: Crack
    incident_mode: str
    incident_angle: float
    coefficients: object
    incident_traction: object
    incident_q: float

    def opening(self,x_mm):
        x=np.atleast_1d(np.asarray(x_mm,float))*.001;s=x/self.crack.a
        if not np.isfinite(s).all():raise ValueError('Finite coordinates required')
        out=np.zeros((2,len(s)),complex);inside=abs(s)<1
        basis=np.array([eval_chebyu(n,s[inside]) for n in range(self.crack.order)])*np.sqrt(1-s[inside]**2)
        out[:,inside]=self.coefficients@basis
        return out

    def scattering(self,outgoing_rad):
        angles=np.atleast_1d(np.asarray(outgoing_rad,float))
        if not np.isfinite(angles).all():raise ValueError('Finite outgoing angles required')
        c=self.crack;s=c.solid;mu=s.density*s.shear**2;lam=s.density*(s.longitudinal**2-2*s.shear**2)
        dx,dz=np.sin(angles),np.cos(angles);out={}
        for mode,speed in [('L',s.longitudinal),('T',s.shear)]:
            k=2*np.pi*c.frequency_hz/speed
            transform=basis_transform(c.order,k*dx,c.a);integrated_opening=self.coefficients@transform
            if mode=='L':tx=2*mu*dz*dx;tz=lam+2*mu*dz**2
            else:tx=mu*(dz**2-dx**2);tz=-2*mu*dx*dz
            out[mode]=np.exp(-1j*np.pi/4)*k/(4*np.pi*s.density*speed**2)*(tx*integrated_opening[0]+tz*integrated_opening[1])
        return out

    def face_residual(self,x_mm):
        """Strong traction residual, reconstructed independently of weak matrix.

        Interior only: tip stresses require a separate endpoint limit.
        Returns residual/incident-traction norm and the reconstructed traction.
        """
        c=self.crack;s=c.solid;x=np.atleast_1d(np.asarray(x_mm,float))*.001;z=x/c.a
        if np.any(abs(z)>=1) or not np.isfinite(z).all():raise ValueError('Strict crack-interior coordinates required')
        mu=s.density*s.shear**2;xi=s.shear/s.longitudinal
        degrees=np.arange(c.order)
        static=-mu*(1-xi*xi)/c.a*(self.coefficients*(degrees+1))@np.array([eval_chebyu(n,z) for n in degrees])
        plus=self.coefficients@c.transforms
        minus=self.coefficients@(c.transforms*((-1.)**degrees[:,None]))
        phase=np.exp(1j*np.outer(c.kT*c.beta,x))
        dynamic=np.empty_like(static)
        for j in (0,1):
            dynamic[j]=-mu*c.kT*c.kT/np.pi*((c.weights*c.correction[j]*plus[j])@phase+(c.weights*c.correction[j]*minus[j])@phase.conj())
        incident=self.incident_traction[:,None]*np.exp(1j*self.incident_q*x)
        residual=static+dynamic+incident
        scale=np.linalg.norm(self.incident_traction)
        return dict(relative_max=float(np.max(np.linalg.norm(residual,axis=0))/scale),
                    relative_l2=float(np.linalg.norm(residual)/np.linalg.norm(incident)),
                    residual_pa=residual,incident_traction_pa=incident)


@functools.lru_cache(maxsize=12)
def prepare(solid,length_mm,frequency_hz,order=None,cutoff=80.,quadrature_scale=1.):
    values=(length_mm,frequency_hz,cutoff,quadrature_scale)
    if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>0 for v in values):raise ValueError('Positive finite geometry, frequency and quadrature controls required')
    if cutoff<=2 or quadrature_scale<.5:raise ValueError('Insufficient integration domain or quadrature density')
    a=length_mm*.001/2;kT=2*np.pi*frequency_hz/solid.shear;K=kT*a;xi=solid.shear/solid.longitudinal
    if order is None:order=2*math.ceil((K+20)/2)
    if not isinstance(order,int) or not 4<=order<=160:raise ValueError('Basis order must be an integer in [4,160]')
    theta,w=_interval(max(160,math.ceil(quadrature_scale*(K+order)*3)),0,np.pi/2)
    b1=xi*np.sin(theta);w1=w*xi*np.cos(theta)
    b2=xi+(1-xi)*np.sin(theta)**2;w2=w*2*(1-xi)*np.sin(theta)*np.cos(theta)
    count=max(200,math.ceil(quadrature_scale*K*cutoff*1.3)+order*4)
    if count>20000:raise ValueError('Spectral integration exceeds supported size')
    t,w=_interval(count,0,np.sqrt(cutoff-1));b3=1+t*t;w3=2*t*w
    beta=np.concatenate([b1,b2,b3]);weights=np.concatenate([w1,w2,w3])
    sx,sz=traction_symbols(beta,solid);static=.5*(1-xi*xi)*beta
    correction=np.array([sx-static,sz-static]);degrees=np.arange(order)
    transforms=basis_transform(order,kT*beta,a);real_amplitudes=transforms/((-1j)**degrees[:,None])
    parity=np.cos((degrees[:,None]-degrees[None,:])*np.pi/2)
    parity[(degrees[:,None]+degrees[None,:])%2!=0]=0
    mu=solid.density*solid.shear**2
    static_matrix=-mu*(1-xi*xi)*np.pi/2*np.diag(degrees+1)
    factor=-2*mu*kT*kT/np.pi
    matrices=np.array([static_matrix+factor*((real_amplitudes*(weights*d))@real_amplitudes.T)*parity for d in correction])
    factors=tuple(lu_factor(m) for m in matrices)
    for array in (beta,weights,correction,transforms,matrices):array.flags.writeable=False
    for lu,pivots in factors:
        lu.flags.writeable=False;pivots.flags.writeable=False
    return Crack(solid,float(length_mm),float(frequency_hz),order,float(cutoff),a,kT,beta,weights,correction,transforms,matrices,factors)


def solve_plane_wave(crack,incident_mode,incident_angle):
    """Native arim reciprocal bases: L incident along propagation;
    T incident opposite the travelling (dz,-dx) axis. Angles from +z to +x
    point toward source/receiver; incident propagation is (-sin,-cos).
    Unit incident displacement. P/SV only, no anti-plane SH.
    """
    if incident_mode not in ('L','T') or not math.isfinite(incident_angle):raise ValueError('L or T mode and finite angle required')
    s=crack.solid;beta=incident_angle;d=np.array([-np.sin(beta),-np.cos(beta)])
    pol=d if incident_mode=='L' else np.array([np.cos(beta),-np.sin(beta)])
    speed=s.longitudinal if incident_mode=='L' else s.shear;k=2*np.pi*crack.frequency_hz/speed
    mu=s.density*s.shear**2;lam=s.density*(s.longitudinal**2-2*s.shear**2)
    traction=1j*k*(lam*np.dot(d,pol)*np.array([0.,1.])+mu*(d[1]*pol+pol[1]*d))
    q=k*d[0];load=-traction[:,None]*basis_transform(crack.order,np.array([-q]),crack.a).ravel()[None,:]
    coefficients=np.array([lu_solve(crack.factors[j],load[j]) for j in (0,1)])
    coefficients.flags.writeable=False
    return Solution(crack,incident_mode,float(beta),coefficients,traction,float(q))


def scattering(incident_rad,outgoing_rad,frequency_hz,length_mm,solid,order=None,cutoff=80.,quadrature_scale=1.):
    inc,out=np.broadcast_arrays(np.asarray(incident_rad,float),np.asarray(outgoing_rad,float))
    if not np.isfinite(inc).all() or not np.isfinite(out).all() or inc.size>10000:raise ValueError('At most 10000 finite angle pairs required')
    crack=prepare(solid,length_mm,frequency_hz,order,cutoff,quadrature_scale)
    result={key:np.empty(inc.size,complex) for key in ('LL','LT','TL','TT')}
    i,o=inc.ravel(),out.ravel()
    for angle in np.unique(i):
        ix=np.flatnonzero(i==angle)
        for mode in ('L','T'):
            waves=solve_plane_wave(crack,mode,float(angle)).scattering(o[ix])
            for received,values in waves.items():result[mode+received][ix]=values
    return {key:values.reshape(inc.shape) for key,values in result.items()}
