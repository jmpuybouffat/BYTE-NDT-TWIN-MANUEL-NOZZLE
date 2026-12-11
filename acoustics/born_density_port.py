"""Reciprocal mechanical pulse-echo port, point Born density inclusion.
Not a crack model. Lamé moduli unchanged; small weak density contrast only.
Effective distributed body-force aperture inside the solid, no physical wedge
or electrical transfer function. Exact direct Green plus local ray reflections.
"""
import math
import numpy as np
from elastic_green import direct_green, reflected_green_geometry
from reflected_paths import solve_paths, segment_in_wall


def prepare_port(solid, source_points_mm, source_polarizations, weights, target_mm,
                 outer_radius_mm=200.,thickness_mm=20.,reflections=True):
    points=np.asarray(source_points_mm,float);polarizations=np.asarray(source_polarizations,float);weights=np.asarray(weights,float);target=np.asarray(target_mm,float)
    if points.ndim!=2 or points.shape[1]!=3 or polarizations.shape!=points.shape or weights.shape!=(len(points),) or target.shape!=(3,):raise ValueError('Inconsistent aperture arrays')
    if not all(np.isfinite(v).all() for v in (points,polarizations,weights,target)) or np.any(weights<0) or abs(weights.sum()-1)>1e-12:raise ValueError('Finite aperture data and unit-sum nonnegative force weights required')
    if np.any(abs(np.linalg.norm(polarizations,axis=1)-1)>1e-10):raise ValueError('Unit source-force polarizations required')
    inner=outer_radius_mm-thickness_mm
    if not 0<inner<outer_radius_mm:raise ValueError('Invalid pipe dimensions')
    if np.any(np.linalg.norm(points[:,:2],axis=1)<=inner) or np.any(np.linalg.norm(points[:,:2],axis=1)>=outer_radius_mm):raise ValueError('Effective body-force aperture must be inside solid')
    if not inner<np.linalg.norm(target[:2])<outer_radius_mm:raise ValueError('Target must be inside solid')
    if not all(segment_in_wall(p,target,outer_radius_mm,inner) for p in points):raise ValueError('Benchmark requires unobstructed direct paths; bore-shadow diffraction is not modeled')
    sources=[]
    for point,pol,weight in zip(points,polarizations,weights):
        channels=[]
        if reflections:
            for mi in ('P','T'):
                for mo in ('P','T'):
                    for path in solve_paths(solid,point,target,mi,mo,outer_radius_mm,thickness_mm):
                        tensor=reflected_green_geometry(solid,path,outer_radius_mm,thickness_mm)
                        channels.append(dict(label='R_'+mi+mo,path=path,vector=tensor@pol*weight))
        sources.append(dict(point=point,polarization=pol,weight=weight,reflected=channels))
    return dict(solid=solid,sources=sources,target=target,outer_radius_mm=outer_radius_mm,thickness_mm=thickness_mm)


def transfer(port,frequency_hz,radius_mm=.02,density_contrast_fraction=.01):
    """Receive displacement / total applied force, in m/N, first Born order.

    Reciprocal transmit/receive averages give omega² Δrho V b.T b, without
    complex conjugation. kT*a<=0.35 and |Δrho/rho|<=0.05 are enforced for this
    point/small-contrast approximation. Reflected terms are asymptotic rays.
    """
    solid=port['solid'];f=frequency_hz
    if not math.isfinite(f) or f<=0 or not math.isfinite(radius_mm) or radius_mm<=0:raise ValueError('Positive finite frequency/radius required')
    if not math.isfinite(density_contrast_fraction) or abs(density_contrast_fraction)>.05:raise ValueError('Weak density contrast |Δrho/rho|<=0.05 required')
    radial=np.linalg.norm(port['target'][:2]);inner=port['outer_radius_mm']-port['thickness_mm']
    if radius_mm>=min(radial-inner,port['outer_radius_mm']-radial):raise ValueError('Inclusion must be wholly inside solid')
    ka=2*math.pi*f*(radius_mm*.001)/solid.shear
    if ka>.35:raise ValueError('Point inclusion requires kT*a <= 0.35')
    fields={'D':np.zeros(3,complex)}
    min_ray_wavelengths=math.inf
    for source in port['sources']:
        fields['D']+=source['weight']*direct_green(solid,source['point'],port['target'],f)@source['polarization']
        for channel in source['reflected']:
            path=channel['path'];value=channel['vector']*np.exp(2j*np.pi*f*path['time_us']*1e-6)
            fields.setdefault(channel['label'],np.zeros(3,complex));fields[channel['label']]+=value
            for length,mode in zip(path['lengths_mm'],path['modes']):
                speed=solid.longitudinal if mode=='P' else solid.shear
                min_ray_wavelengths=min(min_ray_wavelengths,length*.001*f/speed)
    total=sum(fields.values());volume=4*math.pi*(radius_mm*.001)**3/3
    factor=(2*math.pi*f)**2*solid.density*density_contrast_fraction*volume
    pairs={a+'|'+b:factor*np.dot(x,y) for a,x in fields.items() for b,y in fields.items()}
    received=factor*np.dot(total,total)
    return dict(displacement_per_force_m_N=complex(received),pairs=pairs,kT_radius=ka,
        minimum_reflected_leg_wavelengths=min_ray_wavelengths if math.isfinite(min_ray_wavelengths) else None,
        scope='WEAK_POINT_DENSITY_INCLUSION_EFFECTIVE_MECHANICAL_PORT_EXACT_DIRECT_PLUS_ONE_REFLECTION_RAYS')


def synthesize(port,frequencies_hz,force_spectrum_weights,time_us,**inclusion):
    frequencies=np.asarray(frequencies_hz,float);weights=np.asarray(force_spectrum_weights,float);time=np.asarray(time_us,float)
    if frequencies.ndim!=1 or weights.shape!=frequencies.shape or len(frequencies)<2 or time.ndim!=1:raise ValueError('Frequency, excitation and time arrays required')
    if not np.isfinite(frequencies).all() or np.any(np.diff(frequencies)<=0) or not np.isfinite(weights).all() or np.any(weights<0) or weights.sum()<=0 or not np.isfinite(time).all():raise ValueError('Invalid spectral/time sampling')
    if len(time)<2 or np.any(np.diff(time)<=0) or np.max(np.diff(time))*1e-6*frequencies[-1]>.125:raise ValueError('Increasing times with at least 8 samples per highest-frequency period required')
    steps=np.diff(frequencies)
    if not np.allclose(steps,steps[0],rtol=1e-8):raise ValueError('Uniform frequency quadrature required')
    if (time[-1]-time[0])*1e-6>=.5/steps[0]:raise ValueError('Frequency grid too coarse for time window')
    weights=weights/weights.sum()  # unit-peak analytic total force pulse, 1 N
    values=[transfer(port,float(f),**inclusion) for f in frequencies]
    spectrum=np.array([v['displacement_per_force_m_N'] for v in values])
    analytic=np.exp(-2j*np.pi*np.outer(time*1e-6,frequencies))@(spectrum*weights)
    return dict(time_us=time.tolist(),rf_displacement_m=analytic.real.tolist(),envelope_displacement_m=abs(analytic).tolist(),
        transfer_real_m_N=spectrum.real.tolist(),transfer_imag_m_N=spectrum.imag.tolist(),frequency_hz=frequencies.tolist(),
        excitation='UNIT_PEAK_ANALYTIC_FORCE_PULSE_1_N',inclusion=inclusion,
        minimum_reflected_leg_wavelengths=min((v['minimum_reflected_leg_wavelengths'] for v in values if v['minimum_reflected_leg_wavelengths'] is not None),default=None),
        scope=values[0]['scope'],electrical_voltage_calibrated=False,experimental_validation=False)
