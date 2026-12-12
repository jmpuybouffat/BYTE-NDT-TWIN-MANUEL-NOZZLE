"""Python reproduction of the user-supplied Schmerr immersion SDH example.

MHz, mm, microseconds, densities g/cm^3, velocities m/s, voltage V.
FFT convention: positive exponential forward transform, negative inverse.
Beam: 15 Wen–Breazeale Gaussians (1990, Computational Acoustics vol. 2,
pp.181–196), coefficients supplied in gauss_c15.m. Equations follow MGbeam,
I_MGbeam, SDH_PE_MM, exp_systf, FourierT and Wiener_filter.
The experimental reproduction is fluid/solid only. bonded_beam adds a local
paraxial ideal-bonded solid/solid extension, checked separately, without
validating a complete wedge/nozzle or enabling application calibration.
"""
import math
import numpy as np
from scipy.special import jv, struve
from .cavity_cylinder import modal_solution, pulse_echo_per_length
from .elastic_interface import solve as solve_interface

A=np.array([-2.9716+8.6187j,-3.4811+.9687j,-1.3982-.8128j,.0773-.3303j,2.8798+1.6109j,.1259-.0957j,-.2641-.6723j,18.019+7.8291j,.0518+.0182j,-16.9438-9.9384j,.3708+5.4522j,-6.6929+4.0722j,-9.3638-4.9998j,1.5872-15.4212j,19.0024+3.685j])
B=np.array([4.1869-5.156j,3.8398-10.8004j,3.4355-16.3582j,2.4618-27.7134j,5.4699+28.6319j,1.9833-33.2885j,2.9335-22.0151j,6.3036+36.7772j,1.3046-38.465j,6.5889+37.068j,5.5518+22.4255j,5.4013+16.7326j,5.1498+11.1249j,4.9665+5.6855j,4.6296+.3055j])
A.flags.writeable=False;B.flags.writeable=False


def frequency_vector(values):
    f=np.asarray(values,float)
    if f.ndim!=1 or not len(f) or not np.isfinite(f).all() or np.any(f<0):
        raise ValueError('Nonnegative finite frequency vector in MHz required')
    return f


def fourier_positive(signal,dt_us):
    signal=np.asarray(signal)
    if signal.ndim!=1 or not np.isfinite(signal).all() or not math.isfinite(dt_us) or dt_us<=0:
        raise ValueError('Finite waveform and positive sampling interval required')
    return len(signal)*dt_us*np.fft.ifft(signal)


def wiener(output,input_,noise=.03):
    out,inp=np.asarray(output,complex),np.asarray(input_,complex)
    if out.shape!=inp.shape or inp.ndim!=1 or not np.isfinite(out).all() or not np.isfinite(inp).all() or not math.isfinite(noise) or noise<=0:
        raise ValueError('Finite matching spectra and positive regularization required')
    peak=np.max(abs(inp))
    if peak==0:raise ValueError('Zero reference spectrum')
    return out*inp.conj()/(abs(inp)**2+(noise*peak)**2)


def fluid_transmission(cp1,rho1,solid,incidence_deg,mode):
    if mode not in ('P','SV') or not 0<=incidence_deg<90 or min(cp1,rho1)<=0:
        raise ValueError('Fluid P to solid P/SV parameters required')
    si=math.sin(math.radians(incidence_deg));ci=math.cos(math.radians(incidence_deg))
    sp,ss=solid.longitudinal/cp1*si,solid.shear/cp1*si
    cp,cs=np.sqrt(complex(1-sp*sp)),np.sqrt(complex(1-ss*ss))
    density=solid.density/1000  # SI Solid density -> source units g/cm^3
    den=cp+density/rho1*solid.longitudinal/cp1*ci*(4*(solid.shear/solid.longitudinal)**2*ss*cs*sp*cp+1-4*ss*ss*cs*cs)
    if den==0:raise ValueError('Singular fluid/solid transmission')
    return (2*ci*(1-2*ss*ss) if mode=='P' else -4*cp*ss*ci)/den


def beam(frequency_MHz,y_mm,*,solid,mode='P',cp1=1484.,rho1=1.,radius_mm=6.35,z1_mm=50.8,z2_mm=25.4,x_mm=0.,incidence_deg=0.,focal_length_mm=np.inf,R1_mm=np.inf,R2_mm=np.inf,_transmission=None):
    """Normalized complex velocity, shape (axial y samples, frequencies).

    Forward carrier propagation phase is omitted, as in the supplied MGbeam.
    Curvature parameters are local principal interface radii, not flaw radii.
    """
    f=frequency_vector(frequency_MHz)[None,:];y=np.asarray(y_mm,float)[:,None]
    if y.ndim!=2 or not np.isfinite(y).all():raise ValueError('Finite axial coordinates required')
    if mode not in ('P','SV') or not all(math.isfinite(v) and v>0 for v in (cp1,rho1,radius_mm,z1_mm,z2_mm)):
        raise ValueError('Positive immersion beam geometry required')
    for r in (R1_mm,R2_mm,focal_length_mm):
        if math.isnan(r) or r==0:raise ValueError('Nonzero radius/focal length required')
    c2=solid.speed(mode);ci=math.cos(math.radians(incidence_deg));sr=c2/cp1*math.sin(math.radians(incidence_deg))
    if abs(sr)>=1:raise ValueError('Selected transmitted beam is beyond critical angle')
    cr=math.sqrt(1-sr*sr)
    transmission=fluid_transmission(cp1,rho1,solid,incidence_deg,mode) if _transmission is None else complex(_transmission)
    if not np.isfinite(transmission):raise ValueError('Finite transmission coefficient required')
    zr=np.pi*1000*radius_mm**2*f/cp1
    zr=np.where(f==0,np.finfo(float).eps,zr);k1=2*np.pi*1000*f/cp1
    velocity=np.zeros((len(y),f.size),complex)
    for a,b0 in zip(A,B):
        b=b0+1j*zr/focal_length_mm;q=z1_mm-1j*zr/b
        curvature=q*(ci-cp1/c2*cr)
        m1=(ci*ci+curvature/R1_mm)/(cr*cr);m2=1+curvature/R2_mm
        Z1=q/m1;Z2=q/m2
        inv1=1/(Z1+c2/cp1*z2_mm);inv2=1/(Z2+c2/cp1*z2_mm)
        factor=a/(1+1j*b/zr*z1_mm)*transmission*np.sqrt(Z1)*np.sqrt(Z2)*np.sqrt(inv1)*np.sqrt(inv2)
        velocity+=factor*np.exp(1j*k1/2*(inv1*x_mm*x_mm+inv2*y*y))
    if not np.isfinite(velocity).all():raise ValueError('Beam caustic or unsupported numerical configuration')
    return velocity


def bonded_beam(frequency_MHz,y_mm,*,wedge,solid,mode='SV',incidence_deg=0.,**geometry):
    """Paraxial Gaussian beam with local BONDED solid/solid transmission.

    Each selected P/SV branch uses its own Snell angle, speed and complex
    displacement/velocity coefficient from the elastic boundary solve. This
    assumes ideal bonding, not a fluid couplant. No returning wall field,
    transducer system function or automatic calibration is inferred. The
    reference point is the central ray; curved contact uses local radii.
    """
    if mode not in ('P','SV'):raise ValueError('P or SV branch required')
    if set(geometry)&{'cp1','rho1','_transmission'}:raise ValueError('Wedge properties determine transmission')
    interface=solve_interface(wedge,'P',incidence_deg,solid)
    channel=interface['channels']['T_'+mode]
    if channel['evanescent']:raise ValueError('Selected Gaussian branch must propagate')
    return beam(frequency_MHz,y_mm,solid=solid,mode=mode,
                cp1=wedge.longitudinal,rho1=wedge.density/1000,
                incidence_deg=incidence_deg,
                _transmission=complex(channel['real'],channel['imag']),**geometry)


def integrated_squared_beam(frequency_MHz,y_mm,**kwargs):
    y=np.asarray(y_mm,float)
    if y.ndim!=1 or len(y)<2 or np.any(np.diff(y)<=0) or not np.allclose(np.diff(y),y[1]-y[0]):
        raise ValueError('Increasing uniform axial integration grid required')
    v=beam(frequency_MHz,y,**kwargs)
    # Source I_MGbeam uses a rectangle sum, not trapezoidal endpoints.
    return np.sum(v*v,axis=0)*(y[1]-y[0])


def kirchhoff_amplitude(frequency_MHz,radius_mm,speed_m_s):
    f=frequency_vector(frequency_MHz);kb=2000*np.pi*radius_mm*f/speed_m_s
    return kb/2*(jv(1,2*kb)-1j*struve(1,2*kb))+1j*kb/np.pi


def exact_amplitude(frequency_MHz,radius_mm,solid,mode='P'):
    f=frequency_vector(frequency_MHz)
    return np.array([0j if value==0 else pulse_echo_per_length(modal_solution(solid,radius_mm,value*1e6,mode)) for value in f])


def system_function(reference_voltage,dt_us,frequency_MHz,*,solid,cp1=1484.,rho1=1.,radius_mm=6.35,water_path_mm=50.8,water_attenuation=2.479e-5,noise=.03):
    f=frequency_vector(frequency_MHz)
    if len(f)<2 or len(f)>len(reference_voltage)//2+1 or not np.allclose(f,np.arange(len(f))/(len(reference_voltage)*dt_us),atol=1e-8,rtol=1e-10):
        raise ValueError('Frequency grid must match measured reference FFT bins')
    spectrum=fourier_positive(reference_voltage,dt_us)[:len(f)]
    zp=solid.density/1000*solid.longitudinal;zf=rho1*cp1
    reflection=(zp-zf)/(zp+zf)
    arg=2000*np.pi*f*radius_mm**2/(cp1*water_path_mm)
    transfer=2*reflection*np.exp(-2*water_attenuation*f*f*water_path_mm)*(1-np.exp(1j*arg/2)*(jv(0,arg/2)-1j*jv(1,arg/2)))
    return wiener(spectrum,transfer,noise)


def measurement_without_scatter(frequency_MHz,system,integrated_beam,*,solid,mode='P',cp1=1484.,rho1=1.,radius_mm=6.35,z1_mm=50.8,water_attenuation=2.479e-5):
    f=frequency_vector(frequency_MHz);c2=solid.speed(mode);k=2000*np.pi*f/c2
    constant=np.zeros(len(f),complex);nonzero=k>0
    constant[nonzero]=4*(solid.density/1000)*c2/(-1j*k[nonzero]*radius_mm**2*rho1*cp1)
    # Source example declares zero solid attenuation.
    return np.asarray(system)*np.asarray(integrated_beam)*np.exp(-2*water_attenuation*f*f*z1_mm)*constant


def inverse_positive_spectrum(spectrum,dt_us,count=1000,shift_samples=700):
    spectrum=np.asarray(spectrum,complex)
    if spectrum.ndim!=1 or len(spectrum)>count//2 or dt_us<=0 or not np.isfinite(spectrum).all():
        raise ValueError('Finite one-sided spectrum below Nyquist required')
    padded=np.zeros(count,complex);padded[:len(spectrum)]=spectrum;padded[0]/=2
    return np.roll(2*np.real(np.fft.fft(padded)/(count*dt_us)),shift_samples)
