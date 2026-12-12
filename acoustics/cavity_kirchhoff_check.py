"""Independent 2D check of a local elastic Kirchhoff cavity approximation.

This is a diagnostic of a proposed SDH reference kernel, NOT an instrument
calibration or a finite-hole/wedge response. Exact comparison: P/SV cylindrical
partial waves. Geometry in mm, far-field amplitudes returned in sqrt(m).
"""
import math
import numpy as np
from .elastic_crack import local_opening, traction_per_omega
from .cavity_cylinder import modal_solution, far_field


def kirchhoff_backscatter(solid, radius_mm, frequency_hz, mode, nodes=1024):
    if mode not in ('P','SV'):
        raise ValueError('P or SV incidence required')
    if not all(math.isfinite(v) and v>0 for v in (radius_mm,frequency_hz)):
        raise ValueError('Positive finite radius and frequency required')
    if type(nodes) is not int or nodes<64:
        raise ValueError('At least 64 circumference nodes required')
    omega=2*math.pi*frequency_hz;speed=solid.speed(mode);k=omega/speed
    radius=radius_mm*.001
    direction=np.array([1.,0.,0.])
    incident=np.array([1.,0.,0.]) if mode=='P' else np.array([0.,0.,1.])
    # At theta=pi the outgoing P and +e_theta SV bases are -X and -Z.
    receiver=-incident
    integral=0j
    for theta in (np.arange(nodes)+.5)*2*math.pi/nodes:
        radial=np.array([math.cos(theta),0.,math.sin(theta)])
        normal=-radial  # solid outward normal points into the void
        if direction@normal<=1e-10:
            continue  # geometric shadow; creeping/edge fields are not invented
        boundary_displacement=local_opening(solid,'P' if mode=='P' else 'T',direction,incident,normal)
        reciprocal_traction=traction_per_omega(solid,direction,receiver,normal,'P' if mode=='P' else 'T')
        integral+=np.dot(boundary_displacement,reciprocal_traction)*np.exp(2j*k*radius*radial[0])*radius*2*math.pi/nodes
    # Far-field 2D radiating Green coefficient for exp(-i omega t).
    green=np.exp(1j*math.pi/4)/(solid.density*speed**2*math.sqrt(8*math.pi*k))
    return complex(-1j*omega*green*integral)


def compare_backscatter(solid,radius_mm,frequency_hz,mode,nodes=1024):
    solution=modal_solution(solid,radius_mm,frequency_hz,mode)
    exact=complex(far_field(solution,[180])[mode][0]*math.sqrt(.001))
    approximate=kirchhoff_backscatter(solid,radius_mm,frequency_hz,mode,nodes)
    refined=kirchhoff_backscatter(solid,radius_mm,frequency_hz,mode,nodes*2)
    ratio=refined/exact
    return dict(incident_mode=mode,radius_mm=radius_mm,frequency_hz=frequency_hz,
                exact_amplitude_sqrt_m=[exact.real,exact.imag],
                kirchhoff_amplitude_sqrt_m=[refined.real,refined.imag],
                amplitude_difference_db=20*math.log10(abs(ratio)),
                phase_difference_deg=float(np.degrees(np.angle(ratio))),
                relative_complex_error=float(abs(refined-exact)/abs(exact)),
                relative_quadrature_change=float(abs(refined-approximate)/abs(refined)),
                exact_modal_boundary_residual=max(m['boundary_residual'] for m in solution['modes']),
                circumference_nodes=nodes*2,
                connected_to_operator_calibration=False,
                scope='INFINITE_CIRCULAR_CAVITY_PLANE_INCIDENCE_NO_WEDGE_NO_FINITE_ENDS')
