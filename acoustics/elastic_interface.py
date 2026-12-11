"""Lossless isotropic plane interfaces. SI units; exp(i(k.x-omega.t)).
Research foundation, not yet connected to the nozzle application.
P/SV coefficients use travelling polarization bases; SH uses fixed y.
"""
from dataclasses import dataclass
import cmath
import math
import numpy as np

@dataclass(frozen=True)
class Solid:
    density: float
    longitudinal: float
    shear: float

    def __post_init__(self):
        values = (self.density, self.longitudinal, self.shear)
        if not all(math.isfinite(v) and v > 0 for v in values):
            raise ValueError('Material values must be finite and positive')
        if self.longitudinal**2 <= 4*self.shear**2/3:
            raise ValueError('Positive bulk modulus required')

    def speed(self, mode):
        return self.longitudinal if mode == 'P' else self.shear


def wave(solid, mode, kx, omega, direction):
    k = omega / solid.speed(mode)
    q = direction * cmath.sqrt(complex(k*k-kx*kx))
    kv = np.array([kx, 0, q], dtype=complex)
    if mode == 'P':
        e = kv/k
    elif mode == 'SV':
        e = np.array([q/k, 0, -kx/k], dtype=complex)
    else:
        e = np.array([0, 1, 0], dtype=complex)
    mu = solid.density*solid.shear**2
    lam = solid.density*(solid.longitudinal**2-2*solid.shear**2)
    traction = mu*(q*e+kv*e[2])
    traction[2] += lam*np.dot(kv, e)
    flux = omega/2 * np.vdot(e, traction).real
    return e, traction, float(flux), q


def solve(incident_solid, mode, angle_deg, transmitted_solid=None, frequency_hz=4e6):
    """Free surface if transmitted_solid=None, otherwise welded solid interface.

    Incident medium occupies z<0. Returns displacement coefficients, energy
    fractions and normalized boundary residual. No absorption or fluid model.
    """
    if mode not in ('P', 'SV', 'SH'):
        raise ValueError('Mode must be P, SV or SH')
    if not math.isfinite(angle_deg) or not 0 <= angle_deg < 90:
        raise ValueError('Incident angle must be in [0,90) degrees')
    if not math.isfinite(frequency_hz) or frequency_hz <= 0:
        raise ValueError('Frequency must be positive and finite')
    omega = 2*math.pi*frequency_hz
    kx = omega*math.sin(math.radians(angle_deg))/incident_solid.speed(mode)
    inc = wave(incident_solid, mode, kx, omega, 1)
    modes = ['SH'] if mode == 'SH' else ['P', 'SV']
    components = [1] if mode == 'SH' else [0, 2]
    scale = incident_solid.density*incident_solid.speed(mode)*omega
    reflected = [wave(incident_solid, m, kx, omega, -1) for m in modes]
    transmitted = ([] if transmitted_solid is None else
                   [wave(transmitted_solid, m, kx, omega, 1) for m in modes])

    def state(w):
        return np.concatenate((w[0][components], w[1][components]/scale))

    if transmitted:
        matrix = np.column_stack([state(w) for w in reflected] +
                                 [-state(w) for w in transmitted])
        rhs = -state(inc)
    else:
        matrix = np.column_stack([w[1][components]/scale for w in reflected])
        rhs = -inc[1][components]/scale
    coefficients = np.linalg.solve(matrix, rhs)
    residual = float(np.linalg.norm(matrix@coefficients-rhs)/np.linalg.norm(rhs))
    results = {}
    for i, (kind, m, w) in enumerate(
        [('R', m, w) for m, w in zip(modes, reflected)] +
        [('T', m, w) for m, w in zip(modes, transmitted)]):
        a = complex(coefficients[i])
        evanescent = abs(w[3].imag) > 1e-10*omega/incident_solid.shear
        fraction = 0.0 if evanescent else (1 if kind == 'T' else -1)*w[2]/inc[2]*abs(a)**2
        results[kind+'_'+m] = dict(real=a.real, imag=a.imag,
            magnitude=abs(a), phase_deg=math.degrees(cmath.phase(a)),
            energy_fraction=float(fraction), evanescent=evanescent)
    return dict(channels=results, energy_sum=sum(v['energy_fraction'] for v in results.values()),
                boundary_residual=residual, frequency_hz=frequency_hz,
                angle_deg=angle_deg, incident_mode=mode)
