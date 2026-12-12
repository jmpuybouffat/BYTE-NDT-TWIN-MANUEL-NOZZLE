"""Broadband received RF from prepared finite 3D crack mechanical operators.

Frequency matrices are prepared once for a fixed crack/material, then reused
for source motion and all three flaw rotations. Each frequency uses the full
finite-crack solution. No scalar RF, heuristic echo or calibration is substituted.
"""
from dataclasses import dataclass
import math
from time import perf_counter
import numpy as np
from acoustics.finite_crack_force_port import transfer_global

MODEL='FINITE_3D_RECTANGULAR_CRACK_EXACT_GREEN_BROADBAND_INTERNAL_FORCE_V1'


def _frequency_grid(frequencies_hz):
    f=np.asarray(frequencies_hz,float)
    if f.ndim!=1 or len(f)<3 or not np.isfinite(f).all() or np.any(f<=0) or np.any(np.diff(f)<=0):
        raise ValueError('At least three increasing positive finite frequencies required')
    if not np.allclose(np.diff(f),np.diff(f)[0],rtol=1e-10,atol=1e-8):
        raise ValueError('Uniform frequency grid required')
    return f


def synthesize(frequencies_hz,transfer_m_per_N,excitation_density,time_us,force_N=1.):
    """Positive-frequency analytic force pulse; real RF and modulus envelope.

    Trapezoidal frequency weights normalize the analytic excitation to force_N
    at t=0. exp(-i omega t) matches the Green convention. Returns displacement
    in metres, not %FSH. No automatic amplitude rescaling is applied to output.
    """
    f=_frequency_grid(frequencies_hz);values=np.asarray(transfer_m_per_N,complex)
    density=np.asarray(excitation_density,float);time=np.asarray(time_us,float)
    if values.shape!=f.shape or not np.isfinite(values).all():raise ValueError('Finite complex transfer per frequency required')
    if density.shape!=f.shape or not np.isfinite(density).all() or np.any(density<0) or density.sum()<=0:
        raise ValueError('Nonnegative finite excitation density with positive integral required')
    if time.ndim!=1 or len(time)<2 or not np.isfinite(time).all() or np.any(np.diff(time)<=0):
        raise ValueError('Increasing finite time samples required')
    if not math.isfinite(force_N) or force_N<=0:raise ValueError('Positive finite analytic excitation force required')
    if np.max(np.diff(time))*1e-6*f[-1]>.125*(1+1e-12):raise ValueError('At least eight samples per highest frequency period required')
    if (time[-1]-time[0])*1e-6>=.5/(f[1]-f[0]):
        raise ValueError('Frequency grid too coarse for conservative time-window guard')
    weights=density.copy();weights[[0,-1]]*=.5;weights/=weights.sum()
    analytic=force_N*np.exp(-2j*np.pi*np.outer(time*1e-6,f))@(weights*values)
    return dict(model=MODEL,frequency_hz=f.tolist(),time_us=time.tolist(),
                transfer_real_m_N=values.real.tolist(),transfer_imag_m_N=values.imag.tolist(),
                excitation_frequency_weights=weights.tolist(),analytic_force_peak_N=float(force_N),
                rf_displacement_m=analytic.real.tolist(),analytic_imag_displacement_m=analytic.imag.tolist(),
                envelope_displacement_m=abs(analytic).tolist(),
                frequency_period_us=float(1e6/(f[1]-f[0])),harmonic_convention='exp(i*k.x-i*omega*t)',
                operator_connected=False,calibration_applied=False,
                scope='UNBOUNDED_ISOTROPIC_SOLID_INTERNAL_FORCES_NO_WEDGE_NO_WALLS_NO_ELECTRONICS')


@dataclass(frozen=True)
class PreparedBand:
    cracks: tuple

    def __post_init__(self):
        if not isinstance(self.cracks,tuple):raise ValueError('Immutable tuple of prepared frequency operators required')
        _frequency_grid([c.frequency_hz for c in self.cracks])
        first=self.cracks[0]
        if any((c.solid,c.length_mm,c.width_mm)!=(first.solid,first.length_mm,first.width_mm) for c in self.cracks):
            raise ValueError('One material and one crack geometry required across a prepared band')

    @property
    def frequencies_hz(self):return np.array([c.frequency_hz for c in self.cracks])

    @property
    def factor_storage_bytes(self):return sum(v.nbytes for c in self.cracks for entry in c.factors for v in entry)

    def evaluate(self,center_mm,normal,length_axis,sources_mm,polarizations,weights,excitation_density,time_us,force_N=1.,counts=None):
        """Evaluate one pose using existing frequency factors, then synthesize RF.

        Mechanical frame and aperture are frozen for this call and recorded in
        its returned snapshot. Flaw rotations reuse factors; dimension changes
        require a new band. No electrical probe response is inferred.
        """
        # Freeze every mutable caller input once: one RF must never combine
        # frequencies from different probe poses during concurrent motion.
        center_mm=np.array(center_mm,float,copy=True);normal=np.array(normal,float,copy=True)
        length_axis=np.array(length_axis,float,copy=True);sources_mm=np.array(sources_mm,float,copy=True)
        polarizations=np.array(polarizations,float,copy=True);weights=np.array(weights,float,copy=True)
        excitation_density=np.array(excitation_density,float,copy=True);time_us=np.array(time_us,float,copy=True)
        start=perf_counter();values=[]
        for crack in self.cracks:
            result=transfer_global(crack,center_mm,normal,length_axis,sources_mm,polarizations,weights,counts)
            values.append(result['displacement_per_force_m_N'])
        output=synthesize(self.frequencies_hz,values,excitation_density,time_us,force_N)
        output.update(center_mm=np.asarray(center_mm,float).tolist(),normal=np.asarray(normal,float).tolist(),
                      length_axis=np.asarray(length_axis,float).tolist(),sources_mm=np.asarray(sources_mm,float).tolist(),
                      force_polarizations=np.asarray(polarizations,float).tolist(),force_weights=np.asarray(weights,float).tolist(),
                      material=dict(density_kg_m3=self.cracks[0].solid.density,longitudinal_m_s=self.cracks[0].solid.longitudinal,shear_m_s=self.cracks[0].solid.shear),
                      length_mm=self.cracks[0].length_mm,width_mm=self.cracks[0].width_mm,
                      frequency_controls=[dict(frequency_hz=c.frequency_hz,orders=list(c.orders),tail=c.tail,quadrature_scale=c.quadrature_scale) for c in self.cracks],
                      evaluation_seconds=perf_counter()-start)
        return output
