"""Displacement per point force in a homogeneous isotropic solid (SI output).
Exact unbounded Green tensor plus high-frequency one-reflection ray terms.
Harmonic convention exp(-i omega t); points supplied in mm, frequencies Hz.
"""
import cmath
import math
import numpy as np
try:
    from .reflected_paths import stationary_terms
except ImportError:
    from reflected_paths import stationary_terms


def direct_green(solid, source_mm, target_mm, frequency_hz):
    source=np.asarray(source_mm,float);target=np.asarray(target_mm,float)
    if source.shape!=(3,) or target.shape!=(3,) or not np.isfinite(source).all() or not np.isfinite(target).all():raise ValueError('Finite 3-vectors required')
    if not math.isfinite(frequency_hz) or frequency_hz<0:raise ValueError('Frequency must be finite and nonnegative')
    delta=(target-source)*.001;r=np.linalg.norm(delta)
    if r<1e-10:raise ValueError('Singular Green point')
    d=delta/r;dd=np.outer(d,d);identity=np.eye(3);rho=solid.density;ct=solid.shear;cp=solid.longitudinal
    if frequency_hz==0:
        return ((1/ct**2+1/cp**2)*identity+(1/ct**2-1/cp**2)*dd)/(8*math.pi*rho*r)
    w=2*math.pi*frequency_hz;kt=w/ct;kp=w/cp
    gt=cmath.exp(1j*kt*r)/(4*math.pi*r);gp=cmath.exp(1j*kp*r)/(4*math.pi*r)
    if kt*r<.05:
        # Analytic expansion avoids subtracting nearly equal Green functions.
        isotropic=0j;radial=0j
        for n in range(2,15):
            value=(1j**n)*w**(n-2)*r**(n-3)*(ct**(-n)-cp**(-n))/(4*math.pi*math.factorial(n))
            isotropic+=(n-1)*value;radial+=(n-1)*(n-3)*value
        return gt/(rho*ct**2)*identity+(isotropic*identity+radial*dd)/rho
    hp_over_r=(gt*(1j*kt-1/r)-gp*(1j*kp-1/r))/r
    hpp=gt*(-kt**2-2j*kt/r+2/r**2)-gp*(-kp**2-2j*kp/r+2/r**2)
    return gt/(rho*ct**2)*identity+((hpp-hp_over_r)*dd+hp_over_r*identity)/(rho*w*w)


def reflected_green_geometry(solid,path,outer_radius_mm=200.,thickness_mm=20.):
    """Stationary-phase ray prefactor and modal dyad, independent of frequency.

    Inner convex wall, no-caustic positive Hessian required. Local plane
    reflection coefficients and geometrical spreading only. SI units m/N.
    Reflection displacement coefficients are converted to flux normalization
    before combining with a symmetric stationary-phase geometrical prefactor.
    """
    if path['wall']!='inner':raise ValueError('Only convex inner reflection supported; no caustic handling')
    q=np.asarray(path['reflection_mm']);source=np.asarray(path['source_mm']);target=np.asarray(path['target_mm'])
    mi,mo=path['modes'];c1=solid.longitudinal if mi=='P' else solid.shear;c2=solid.longitudinal if mo=='P' else solid.shear
    radius=outer_radius_mm-thickness_mm
    parameters=[radius*math.atan2(q[1],q[0]),q[2]]
    _,_,_,hessian=stationary_terms(parameters,source,target,radius,c1/1000,c2/1000)
    # 1 us/mm² = 1 s/m²: the Hessian numerical values are already SI.
    eigen=np.linalg.eigvalsh(hessian)
    if min(eigen)<=1e-12:raise ValueError('Caustic or non-positive stationary Hessian unsupported')
    d1,d2=map(np.asarray,path['directions']);n=np.asarray(path['normal'])
    ci=float(np.dot(d1,n));co=-float(np.dot(d2,n))
    tangential=d1-ci*n;sine=np.linalg.norm(tangential)
    if sine>1e-10:t=tangential/sine
    else:
        axis=np.eye(3)[np.argmin(abs(n))];t=np.cross(axis,n);t/=np.linalg.norm(t)
    sin_out=np.linalg.norm(d2+co*n)
    ei=d1 if mi=='P' else ci*t-sine*n
    eo=d2 if mo=='P' else -co*t-sin_out*n
    channel=path['interface_coefficient'];r=complex(channel['real'],channel['imag'])
    flux_r=r*math.sqrt(c2*co/(c1*ci))
    l1,l2=[v*.001 for v in path['lengths_mm']]
    factor=math.sqrt(ci*co)/(4*math.pi*solid.density*(c1*c2)**1.5*l1*l2*math.sqrt(np.linalg.det(hessian)))
    tensor=flux_r*np.outer(eo,ei)
    if mi==mo=='T':
        sh=np.cross(n,t)
        tensor+=np.outer(sh,sh)  # free SH reflection coefficient +1 in fixed-y basis
    return factor*tensor


def reflected_green(solid,path,frequency_hz,outer_radius_mm=200.,thickness_mm=20.):
    if not math.isfinite(frequency_hz) or frequency_hz<=0:raise ValueError('Positive frequency required for ray Green function')
    return reflected_green_geometry(solid,path,outer_radius_mm,thickness_mm)*cmath.exp(2j*math.pi*frequency_hz*path['time_us']*1e-6)
