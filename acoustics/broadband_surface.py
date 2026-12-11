"""Broadband scalar Kirchhoff response of a finite planar reflector.
Effective aperture inside a homogeneous solid; no wedge or elastic conversion.
Lengths mm, speed mm/us, frequency MHz, time us. exp(i k r - i omega t).
"""
import numpy as np


def rectangle(center, normal, axis, length, width, count):
    n=np.asarray(normal,dtype=float); n=n/np.linalg.norm(n)
    u=np.asarray(axis,dtype=float); u=u-n*np.dot(n,u);u=u/np.linalg.norm(u)
    v=np.cross(n,u)
    coordinates=(np.arange(count)+.5)/count-.5
    points=np.array([np.asarray(center)+a*length*u+b*width*v for a in coordinates for b in coordinates])
    return points,n,length*width/count**2


def response(depth_mm=20., lateral_mm=20., tilt_deg=45., length_mm=6., width_mm=3.,
             frequency_mhz=4., bandwidth_fraction=.5, speed_mm_us=3.24,
             aperture_count=10, surface_count=18, samples=1024, dt_us=.025):
    values=(depth_mm,length_mm,width_mm,frequency_mhz,bandwidth_fraction,speed_mm_us,dt_us)
    if not all(np.isfinite(v) and v>0 for v in values):raise ValueError('Positive finite physical parameters required')
    if not np.isfinite(lateral_mm) or not np.isfinite(tilt_deg):raise ValueError('Finite position and angle required')
    if not all(isinstance(v,int) and 2<=v<=64 for v in (aperture_count,surface_count)):
        raise ValueError('Quadrature count must be between 2 and 64')
    if not isinstance(samples,int) or not 128<=samples<=8192:raise ValueError('Invalid sample count')
    if frequency_mhz*(1+2*bandwidth_fraction)>=.5/dt_us:raise ValueError('Insufficient temporal sampling')
    center=np.array([lateral_mm,0.,-depth_mm])
    direction=center/np.linalg.norm(center)
    aperture,_,_=rectangle([0,0,0],direction,[0,1,0],8.,9.,aperture_count)
    theta=np.radians(tilt_deg)
    normal=np.array([-np.sin(theta),0,np.cos(theta)])
    surface,normal,area=rectangle(center,normal,[0,1,0],length_mm,width_mm,surface_count)
    # Orient the two-sided reflector towards the aperture.
    if np.dot(normal,-center)<0:normal=-normal
    delta=surface[:,None,:]-aperture[None,:,:]
    distances=np.linalg.norm(delta,axis=2)
    if distances.min()<.5:raise ValueError('Reflector too close to aperture')
    rays=delta/distances[:,:,None]
    emit=np.maximum(0,np.einsum('sai,i->sa',rays,direction))
    mu=np.maximum(0,-np.einsum('sai,i->sa',rays,normal))
    geometric_center_time=2*np.linalg.norm(center)/speed_mm_us
    max_time=2*distances.max()/speed_mm_us
    sigma_f=frequency_mhz*bandwidth_fraction/2.355
    if max_time+6/(2*np.pi*sigma_f)>=samples*dt_us:
        raise ValueError('Time window too short; increase samples')
    frequencies=np.fft.rfftfreq(samples,dt_us)
    spectrum=np.zeros(len(frequencies),complex)
    excitation=np.exp(-.5*((frequencies-frequency_mhz)/sigma_f)**2)
    for i,f in enumerate(frequencies):
        if excitation[i]<1e-10 or f==0:continue
        k=2*np.pi*f/speed_mm_us
        green=emit*np.exp(1j*k*distances)/distances
        incident=green.mean(axis=1)
        incident_mu=(green*mu).mean(axis=1)
        # Monostatic aperture: reciprocal Tx/Rx products, including obliquity.
        spectrum[i]=1j*k/(4*np.pi)*area*np.sum(2*incident*incident_mu)*excitation[i]
    spectrum[0]=0;spectrum[-1]=0
    rf=np.fft.irfft(spectrum.conjugate(),n=samples)
    return dict(model='BROADBAND_SCALAR_FINITE_SURFACE_KIRCHHOFF',
        scope='Direct path, homogeneous equivalent solid, effective aperture; no wedge, wall reflections or elastic flaw scattering',
        time_us=(np.arange(samples)*dt_us).tolist(),rf=rf.tolist(),
        frequency_mhz=frequencies.tolist(),spectrum_real=spectrum.real.tolist(),spectrum_imag=spectrum.imag.tolist(),
        center_time_us=float(geometric_center_time),peak_time_us=float(np.argmax(abs(rf))*dt_us),
        peak_relative_amplitude=float(max(abs(rf))),normalization='Relative model units; no instrument calibration; fixed FFT and excitation conventions',
        parameters=dict(depth_mm=depth_mm,lateral_mm=lateral_mm,tilt_deg=tilt_deg,length_mm=length_mm,width_mm=width_mm,
            frequency_mhz=frequency_mhz,bandwidth_fraction=bandwidth_fraction,speed_mm_us=speed_mm_us,
            aperture_count=aperture_count,surface_count=surface_count,samples=samples,dt_us=dt_us),
        validated_experimentally=False)
