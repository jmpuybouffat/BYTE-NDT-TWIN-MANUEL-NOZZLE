"""Computed direct TT reference responses; no scalar/instrument profile reused.

This produces candidate numerical DAC references, NOT applied calibration.
Finite-length beam integration of an infinite-cylinder scattering kernel;
no end-cap, cross-mode or axial-obliquity scattering correction is implied.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from .elastic_interface import Solid
from .wedge_paths import incident_angle_deg
from .wedge_sdh_port import prepare,MODEL
from .crack_broadband_3d import synthesize
from .elastic_calibration import build_gain_law


def run(output):
    steel=Solid(7850,5920,3240);wedge=Solid(1050,2362.2,1100)
    f0=4e6;frequencies=np.linspace(3e6,5e6,65);sigma=f0*.25/2.355
    alpha=np.radians(incident_angle_deg(45,wedge.longitudinal,steel.shear));height=8.
    context=dict(probe={'id':'DECLARED_MWB45_4MHZ_INTERNAL_FORCE_EXERCISE'},
                 materials={'steel':vars(steel),'wedge':vars(wedge)},
                 spectrum={'frequency_hz':frequencies.tolist(),'gaussian_sigma_hz':sigma},
                 source_normalization={'force_N':1.,'kind':'LONGITUDINAL_COMPONENT_OF_INTERNAL_FORCE_IN_WEDGE','height_mm':height},
                 path_family='TT_DIRECT')
    revision=hashlib.sha256(b''.join(p.read_bytes() for p in [Path(__file__).with_name('wedge_sdh_port.py'),Path(__file__).with_name('wedge_paths.py'),Path(__file__).with_name('cavity_cylinder.py')])).hexdigest()
    references=[];records=[]
    for index,(hole_x,depth) in enumerate([(30.,5.),(60.,10.),(90.,15.)],1):
        entry=hole_x-depth # 45 degree nominal TT ray
        source=[entry-height*np.tan(alpha),0.,-height]
        pol=[np.sin(alpha),0.,np.cos(alpha)]
        args=dict(steel=steel,wedge=wedge,center_mm=[hole_x,0.,depth],axis=[0.,1.,0.],
                  radius_mm=1.5,length_mm=10.,sources_mm=[source],polarizations=[pol],weights=[1.],mode='T')
        field=prepare(**args,nodes=64);fine=prepare(**args,nodes=128)
        transfer=np.array([field.evaluate(float(f))['displacement_per_force_m_N'] for f in frequencies])
        refined=np.array([fine.evaluate(float(f))['displacement_per_force_m_N'] for f in frequencies])
        lo=2*min(field.delays_s)*1e6-3/(2*np.pi*sigma)*1e6
        hi=2*max(field.delays_s)*1e6+3/(2*np.pi*sigma)*1e6
        time=np.linspace(lo,hi,int(np.ceil((hi-lo)*5e6*1e-6*16))+1)
        rf=synthesize(frequencies,transfer,np.exp(-.5*((frequencies-f0)/sigma)**2),time)
        rf.update(model=MODEL,response_kind='ELASTIC_CALIBRATION_REFERENCE',
                  operator_connected=False,calibration_applied=False,
                  scope=dict(field.metadata),reference_family='TT_DIRECT',
                  source='LONGITUDINAL_COMPONENT_OF_INTERNAL_FORCE_IN_WEDGE')
        envelope=np.array(rf['envelope_displacement_m']);peak=int(np.argmax(envelope))
        expected_time=2e3*(height/(wedge.longitudinal*np.cos(alpha))+depth/(steel.shear*np.cos(np.pi/4)))
        reference=dict(response_kind='ELASTIC_CALIBRATION_REFERENCE',reference_id='EXERCISE_H'+str(index),solver_revision=revision,context=context,
                       path_mm=field.central_steel_path_mm,peak_displacement_m=float(envelope[peak]),peak_time_us=float(time[peak]))
        references.append(reference)
        records.append(dict(reference=reference,rf=rf,source_positions_mm=[source],force_polarizations=[pol],
                            model=MODEL,scope=dict(field.metadata),
                            relative_spectrum_change_64_to_128=float(np.linalg.norm(refined-transfer)/np.linalg.norm(refined)),
                            geometric_central_roundtrip_us=2*field.central_one_way_time_us,
                            nominal_snell_roundtrip_us=float(expected_time),
                            geometric_time_difference_us=float(2*field.central_one_way_time_us-expected_time)))
    law=build_gain_law(references,context,1e-12)
    report=dict(model=MODEL,source_revision=revision,reference_context=context,references=records,candidate_gain_law=law,
                operator_calibration_connected=False,independent_measurements=False,instrument_qualification=False,
                limitations=['Cross-section beam-uniformity assumption has not been validated for these cases.',
                             'Local axial ray obliquity is reported but its scattering correction is omitted.',
                             'Infinite cylindrical kernel with finite axial beam integration; no hole-end scattering.',
                             'Only direct same-mode TT compliance; no cross-mode, wall-return, V1 or complete nozzle validation.'])
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({r['reference']['reference_id']:{'peak_pm':r['reference']['peak_displacement_m']*1e12,
                       'time_us':r['reference']['peak_time_us'],'refinement':r['relative_spectrum_change_64_to_128'],
                       'geometry_time_error_us':r['geometric_time_difference_us'],
                       'max_axial_obliquity_deg':r['scope']['maximum_local_axial_obliquity_deg']}
                      for r in records},indent=2))
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output)
