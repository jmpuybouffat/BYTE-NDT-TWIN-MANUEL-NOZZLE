"""Reproduce the supplied P-wave immersion example; preserve timing discrepancies.

Usage: python -m acoustics.benchmark_schmerr_sdh --data-dir DIR --output-dir DIR
The measured MAT files are user-provided Springer example data, not nozzle data.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from scipy.signal import correlate,correlation_lags
from .elastic_interface import Solid
from .schmerr_sdh import (integrated_squared_beam,system_function,measurement_without_scatter,
    exact_amplitude,kirchhoff_amplitude,fourier_positive,wiener,inverse_positive_spectrum)


def run(data_dir,output_dir):
    data_dir,output_dir=Path(data_dir),Path(output_dir);output_dir.mkdir(parents=True,exist_ok=True)
    files={name:data_dir/name for name in ('SDH_ref.mat','SDH_flaw_1.mat')}
    ref=loadmat(files['SDH_ref.mat']);flaw=loadmat(files['SDH_flaw_1.mat'])
    time_ref=ref['t_ref'].ravel();time=flaw['texp'].ravel()
    reference=ref['ref'].ravel();measured=flaw['vexp'].ravel()
    dt=float(np.median(np.diff(time)))
    if len(time)!=1000 or len(time_ref)!=1000 or not np.allclose(np.diff(time),dt,rtol=0,atol=2e-14) or not np.allclose(np.diff(time_ref),dt,rtol=0,atol=2e-14):
        raise ValueError('Expected uniformly sampled 1000-point example records')
    f=np.arange(200)/(1000*dt);y=np.linspace(-50,50,500);solid=Solid(2750,6416,3163)
    integral=integrated_squared_beam(f,y,solid=solid)
    fine=integrated_squared_beam(f,np.linspace(-50,50,1000),solid=solid)
    exact=exact_amplitude(f,.5,solid,'P');po=kirchhoff_amplitude(f,.5,6416)
    measured_spectrum=fourier_positive(measured,dt)[:200]
    # Example1 inherits setup_maker's en=.01; deconvolve1 sets en=.03 explicitly.
    system=system_function(reference,dt,f,solid=solid,noise=.01)
    kernel=measurement_without_scatter(f,system,integral,solid=solid)
    system_deconv=system_function(reference,dt,f,solid=solid,noise=.03)
    deconv_kernel=measurement_without_scatter(f,system_deconv,integral,solid=solid)
    experimental=wiener(measured_spectrum,deconv_kernel,.03)
    supported=abs(deconv_kernel)>.2*max(abs(deconv_kernel))
    curves={};metrics={}
    for name,scattering in [('kirchhoff',po),('elastic_separation',exact)]:
        raw=inverse_positive_spectrum(kernel*scattering,dt,1000,0)
        scripted=inverse_positive_spectrum(kernel*scattering,dt,1000,700)
        lag=int(correlation_lags(1000,1000)[np.argmax(correlate(measured,scripted))])
        aligned=np.roll(scripted,lag)
        curves[name]={'no_circular_shift_V':raw.tolist(),'script_700_shift_V':scripted.tolist()}
        metrics[name]={
            'peak_voltage_V':float(max(abs(scripted))),
            'peak_ratio_to_measurement_db':float(20*np.log10(max(abs(scripted))/max(abs(measured)))),
            'literal_script_correlation':float(np.corrcoef(scripted,measured)[0,1]),
            'literal_script_relative_waveform_error':float(np.linalg.norm(scripted-measured)/np.linalg.norm(measured)),
            'diagnostic_best_circular_shift_samples':lag,
            'diagnostic_shift_us':lag*dt,
            'diagnostic_aligned_correlation':float(np.corrcoef(aligned,measured)[0,1]),
            'diagnostic_aligned_relative_waveform_error':float(np.linalg.norm(aligned-measured)/np.linalg.norm(measured)),
            'diagnostic_alignment_is_not_time_of_flight_validation':True}
    report={
        'model':'SCHMERR_SDH_P_IMMERSION_15_GAUSSIAN_REPRODUCTION_V1',
        'source_scripts':['SDH_example1.m','SDH_deconvolve1.m','SDH_PE_MM.m','I_MGbeam.m','exp_systf.m'],
        'execution':'Python transcription; original MATLAB scripts not executed',
        'input_sha256':{name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in files.items()},
        'setup':{'solid_density_kg_m3':2750,'solid_VL_m_s':6416,'solid_VT_m_s':3163,
                 'water_VL_m_s':1484,'probe_diameter_mm':12.7,'water_path_mm':50.8,
                 'solid_path_mm':25.4,'SDH_diameter_mm':1.,'incident_mode':'P','incidence_deg':0,
                 'gaussians':15,'SDH_axial_points':500,'sample_interval_us':dt,
                 'voltage_model_noise_parameter':.01,'deconvolution_noise_parameter':.03},
        'beam_integral_500_to_1000_relative_change':float(np.linalg.norm(fine-integral)/np.linalg.norm(fine)),
        'measured_peak_voltage_V':float(max(abs(measured))),
        'deconvolution_supported_threshold_fraction':.2,
        'deconvolution_magnitude_relative_error_supported':float(np.linalg.norm(abs(experimental[supported])-abs(exact[supported]))/np.linalg.norm(abs(exact[supported]))),
        'comparison':metrics,'operator_calibration_connected':False,
        'scope':'P-wave immersion example only. No solid wedge, SV contact calibration or complete nozzle validation.',
        'timing_note':'The source script applies c_shift(vt,700). Literal shift is retained and does not align these records. Best-shift diagnostics are not fitted calibration or flight-time verification.',
        'frequency_MHz':f.tolist(),'time_us_from_flaw_window_start':(time-time[0]).tolist(),
        'measured_voltage_V':measured.tolist(),'waveforms':curves,
        'exact_scattering_A_per_L_real':exact.real.tolist(),'exact_scattering_A_per_L_imag':exact.imag.tolist(),
        'deconvolved_scattering_A_per_L_real':experimental.real.tolist(),'deconvolved_scattering_A_per_L_imag':experimental.imag.tolist(),
        'deconvolution_supported':supported.tolist()}
    (output_dir/'SDH_SCHMERR_REPRODUCTION.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(14,9),layout='constrained');clock=time-time[0]
    for ax,kind,title in [(axes[0,0],'script_700_shift_V','Script original : décalage 700 / Literal 700-sample shift'),
                          (axes[0,1],'no_circular_shift_V','Sans décalage circulaire / Without circular shift')]:
        ax.plot(clock,measured,color='black',label='Mesure fournie / Supplied measurement')
        for name,label in [('kirchhoff','Kirchhoff'),('elastic_separation','Élastique / Elastic')]:
            ax.plot(clock,curves[name][kind],label=label,alpha=.8)
        ax.set(title=title,xlabel='Origine de fenêtre / Window origin (µs)',ylabel='V');ax.grid(alpha=.25);ax.legend(fontsize=8)
    ax=axes[1,0];ax.plot(f,abs(exact),label='Séparation élastique / Elastic separation')
    ax.plot(f,abs(po),label='Kirchhoff',linestyle='--');ax.plot(f,abs(experimental),label='Déconvolution / Deconvolved',alpha=.8)
    ax.set(xlabel='MHz',ylabel='|A/L|',title='Amplitude de diffusion SDH / SDH scattering magnitude',xlim=(0,12));ax.legend(fontsize=8);ax.grid(alpha=.25)
    ax=axes[1,1];ax.plot(f,abs(deconv_kernel)/max(abs(deconv_kernel)),label='Noyau / Measurement kernel')
    ax.fill_between(f,0,1,where=supported,alpha=.15,label='Bande analysée / Analysed band')
    ax.set(xlabel='MHz',ylabel='Normalisé / Normalized',title='Domaine de déconvolution / Deconvolution support',xlim=(0,12));ax.legend(fontsize=8);ax.grid(alpha=.25)
    fig.suptitle('Schmerr : SDH Ø1 mm — onde P, immersion / P-wave immersion\nReproduction Python ; ne valide pas le nozzle sous sabot / Does not validate the wedge-coupled nozzle')
    fig.savefig(output_dir/'SDH_SCHMERR_REPRODUCTION.png',dpi=150);fig.savefig(output_dir/'SDH_SCHMERR_REPRODUCTION.pdf');plt.close(fig)
    summary={key:report[key] for key in ['model','setup','beam_integral_500_to_1000_relative_change','measured_peak_voltage_V','deconvolution_magnitude_relative_error_supported','comparison','scope','timing_note']}
    (output_dir/'SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--data-dir',type=Path,required=True);parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args();print(json.dumps(run(args.data_dir,args.output_dir),indent=2))
