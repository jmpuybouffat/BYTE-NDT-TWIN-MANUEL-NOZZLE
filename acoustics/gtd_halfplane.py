"""Canonical Sommerfeld half-plane diffraction, elastic anti-plane SH.

Infinite straight traction-free edge, isotropic solid, invariant along edge.
This is the decoupled scalar SH problem, NOT coupled P/SV edge diffraction.
Convention exp(-i omega t); polar angle 0..2pi around the cut along +x.
Incident displacement exp(-i*k*r*cos(phi-phi0)), unit amplitude.
D has units sqrt(m); u_diff = D*exp(i*k*r)/sqrt(r).
The nonuniform GTD term must not be added to a finite-crack Kirchhoff integral
without subtracting its overlapping edge asymptotics. Not an operator echo.
"""
import cmath
import math


def _parameters(frequency_hz, shear_speed_m_s, radius_m, incident_deg, observed_deg):
    if not all(math.isfinite(x) for x in (frequency_hz,shear_speed_m_s,radius_m,incident_deg,observed_deg)):
        raise ValueError('Finite parameters required')
    if min(frequency_hz,shear_speed_m_s,radius_m)<=0:raise ValueError('Positive frequency, speed and range required')
    if not 0<incident_deg<360 or not 0<=observed_deg<=360:raise ValueError('Angles measured around the cut: incident (0,360), observed [0,360]')
    phi0=math.radians(incident_deg);phi=math.radians(observed_deg)
    k=2*math.pi*frequency_hz/shear_speed_m_s
    return k,phi0,phi


def diagnostics(frequency_hz,shear_speed_m_s,radius_m,incident_deg,observed_deg):
    k,phi0,phi=_parameters(frequency_hz,shear_speed_m_s,radius_m,incident_deg,observed_deg)
    c1=math.cos((phi-phi0)/2);c2=math.cos((phi+phi0)/2)
    x1=math.sqrt(2*k*radius_m)*c1;x2=math.sqrt(2*k*radius_m)*c2
    return dict(wavelength_m=shear_speed_m_s/frequency_hz,kr=k*radius_m,
                incident_transition_parameter=x1,reflected_transition_parameter=x2,
                gtd_domain_accepted=k*radius_m>=50 and min(abs(x1),abs(x2))>=3,
                domain_rule='kr >= 50 and both absolute Fresnel transition parameters >= 3; screening criterion, not a global error bound')


def coefficient(frequency_hz,shear_speed_m_s,incident_deg,observed_deg):
    """Neumann half-plane GTD coefficient; excludes both transition poles."""
    k,phi0,phi=_parameters(frequency_hz,shear_speed_m_s,1.,incident_deg,observed_deg)
    cosines=[math.cos((phi-phi0)/2),math.cos((phi+phi0)/2)]
    if min(map(abs,cosines))<1e-10:raise ValueError('GTD pole: a uniform Sommerfeld/UTD formulation is required')
    return -cmath.exp(1j*math.pi/4)/(2*math.sqrt(2*math.pi*k))*sum(1/c for c in cosines)


def diffracted_field(frequency_hz,shear_speed_m_s,radius_m,incident_deg,observed_deg):
    domain=diagnostics(frequency_hz,shear_speed_m_s,radius_m,incident_deg,observed_deg)
    if not domain['gtd_domain_accepted']:raise ValueError('Outside screened GTD domain: near edge or shadow/specular transition; use a uniform solution')
    k=domain['kr']/radius_m
    return coefficient(frequency_hz,shear_speed_m_s,incident_deg,observed_deg)*cmath.exp(1j*k*radius_m)/math.sqrt(radius_m)


def geometrical_field(frequency_hz,shear_speed_m_s,radius_m,incident_deg,observed_deg):
    k,phi0,phi=_parameters(frequency_hz,shear_speed_m_s,radius_m,incident_deg,observed_deg)
    result=0j
    for angle in (phi-phi0,phi+phi0):
        c=math.cos(angle/2)
        result+=(1. if c>1e-12 else 0. if c < -1e-12 else .5)*cmath.exp(-1j*k*radius_m*math.cos(angle))
    return result


def exact_field(frequency_hz,shear_speed_m_s,radius_m,incident_deg,observed_deg):
    """Uniform exact canonical reference. SciPy only for research verification."""
    from scipy.special import erfc
    k,phi0,phi=_parameters(frequency_hz,shear_speed_m_s,radius_m,incident_deg,observed_deg)
    result=0j
    for angle in (phi-phi0,phi+phi0):
        x=math.sqrt(2*k*radius_m)*math.cos(angle/2)
        fresnel=.5*erfc(-cmath.exp(-1j*math.pi/4)*x)
        result+=cmath.exp(-1j*k*radius_m*math.cos(angle))*fresnel
    return complex(result)
