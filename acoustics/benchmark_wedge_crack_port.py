"""Offline gated 4 MHz RF: curved wedge contact -> finite crack -> wedge return.

OPENBLAS_NUM_THREADS=1 python -m acoustics.benchmark_wedge_crack_port --jobs 2
Wedge elastic data are explicit examples, not measured MWB/Rexolite properties.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor,as_completed
import json
from pathlib import Path
from time import perf_counter
import math
import numpy as np
from .elastic_interface import Solid
from .wedge_paths import incident_angle_deg
from .wedge_crack_port import prepare as prepare_field,transfer,MODEL
from .crack_operator_cache import get_or_prepare
from .crack_broadband_3d import synthesize

_STEEL=Solid(7850,5920,3240)
_WEDGE=Solid(1050,2362.2,1100)
_FIELDS=None


def controls(frequency):
    kT=2*np.pi*frequency/_STEEL.shear
    return (2*math.ceil((kT*.003+15)/2),2*math.ceil((kT*.0015+17)/2))


def _initialize(fields):
    global _FIELDS
    _FIELDS=fields


def frequency_case(frequency):
    start=perf_counter()
    crack,hit=get_or_prepare(_STEEL,6,3,float(frequency),controls(frequency),tail=55)
    elapsed=perf_counter()-start;values=[];parts=[];durations=[]
    for field in _FIELDS:
        start=perf_counter();result=transfer(crack,field,components=True);durations.append(perf_counter()-start)
        z=result['displacement_per_force_m_N'];values.append([z.real,z.imag])
        parts.append({key:[value.real,value.imag] for key,value in result['components'].items()})
    return dict(frequency_hz=float(frequency),orders=list(crack.orders),tail=crack.tail,
                preparation_seconds=elapsed,operator_cache_hit=hit,prepared_evaluation_seconds=durations,
                transfer_real_imag_m_per_N_by_pose=values,components_real_imag_m_per_N_by_pose=parts)


def run(jobs=2):
    start=perf_counter();alpha=np.deg2rad(incident_angle_deg(45,_WEDGE.longitudinal,_STEEL.shear))
    span=8*np.tan(alpha)+10
    base=dict(steel=_STEEL,wedge=_WEDGE,length_mm=6,width_mm=3,center_mm=[190,0,0],
              normal=[2**-.5,0,-2**-.5],length_axis=[0,1,0],sources_mm=[[208,0,-span]],
              polarizations=[[-np.cos(alpha),0,np.sin(alpha)]],weights=[1],contact_geometry='cylinder')
    coarse=prepare_field(**base,counts=(48,36));fine=prepare_field(**base,counts=(64,48))
    crack,_=get_or_prepare(_STEEL,6,3,4e6,controls(4e6),tail=55)
    a=transfer(crack,coarse)['displacement_per_force_m_N'];b=transfer(crack,fine)['displacement_per_force_m_N']
    error=float(abs(a-b)/abs(b));counts=(48,36) if error<.001 else (64,48)
    reference=coarse if counts==(48,36) else fine
    fields=(reference,)+tuple(prepare_field(**dict(base,sources_mm=[[208,0,-span+offset]]),counts=counts) for offset in (-.5,.5))
    print(json.dumps(dict(stage='illumination_ready',projection_refinement_relative_error=error,counts=counts,
                          elapsed_seconds=perf_counter()-start)),flush=True)
    frequency=np.linspace(3e6,5e6,33);records=[]
    with ProcessPoolExecutor(max_workers=jobs,initializer=_initialize,initargs=(fields,)) as pool:
        pending={pool.submit(frequency_case,float(value)):value for value in frequency}
        for future in as_completed(pending):
            record=future.result();records.append(record)
            print(json.dumps(dict(completed=len(records),total=len(frequency),frequency_hz=record['frequency_hz'],
                                  operator_cache_hit=record['operator_cache_hit'],preparation_seconds=record['preparation_seconds'])),flush=True)
    records.sort(key=lambda r:r['frequency_hz'])
    # Absolute gated clock. Geometry predicts first direct two-way paths inside
    # this gate. This is not a full zero-to-20-us raw instrument trace.
    clock=np.linspace(11,18.5,601);density=np.exp(-.5*((frequency-4e6)/(1e6/2.355))**2)
    captures=[]
    for index,(field,name) in enumerate(zip(fields,('reference','source_z_minus_0_5_mm','source_z_plus_0_5_mm'))):
        values=np.array([r['transfer_real_imag_m_per_N_by_pose'][index] for r in records])
        output=synthesize(frequency,values[:,0]+1j*values[:,1],density,clock)
        output.update(model=MODEL,state=name,sources_mm=field.sources_mm.tolist(),force_polarizations=field.polarizations.tolist(),
                      source='LONGITUDINAL_COMPONENT_OF_INTERNAL_FORCE_IN_WEDGE',surface_quadrature=list(field.counts),
                      scope='SINGLE_TRANSMISSION_RAY_WEDGE_FIELD_HOMOGENEOUS_FINITE_CRACK_NO_INTERFACE_SELF_INTERACTION_NO_WALL_RETURNS')
        components={}
        for key in ('PP','PT','TP','TT'):
            pairs=np.array([r['components_real_imag_m_per_N_by_pose'][index][key] for r in records])
            part=synthesize(frequency,pairs[:,0]+1j*pairs[:,1],density,clock)
            components[key]=dict(rf_displacement_m=part['rf_displacement_m'],envelope_displacement_m=part['envelope_displacement_m'])
        output['components']=components
        output['one_way_ray_times_us_by_steel_mode']={mode:[float(np.min(field.term_delays_s[field.term_modes==i])*1e6),float(np.max(field.term_delays_s[field.term_modes==i])*1e6)] for i,mode in enumerate(('P','T'))}
        captures.append(output)
    return dict(schema='BYTE_NDT_WEDGE_FINITE_CRACK_GATED_RF_RESEARCH_V1',model=MODEL,
                material_example=dict(steel_density_kg_m3=7850,steel_longitudinal_m_s=5920,steel_shear_m_s=3240,
                                      wedge_density_kg_m3=1050,wedge_longitudinal_m_s=2362.2,wedge_shear_m_s=1100,
                                      wedge_status='DECLARED_EXAMPLE_NOT_CERTIFIED_MWB_OR_REXOLITE'),
                geometry=dict(outer_radius_mm=200,wall_mm=20,crack_length_mm=6,crack_width_mm=3,
                              crack_center_mm=[190,0,0],crack_normal=base['normal'],crack_length_axis=base['length_axis']),
                nominal_central_refraction_deg=45,center_frequency_hz=4e6,excitation_density_fwhm_hz=1e6,
                contact='PERFECTLY_BONDED_LOCAL_INTERFACE_NO_FLUID_FILM',
                projection_refinement_relative_error=error,frequency_controls=records,captures=captures,
                elapsed_seconds=perf_counter()-start,operator_connected=False,calibration_applied=False,experimental_validation=False,
                limitation='Absolute gated clock 11-18.5 us, not full raw trace. Frequency/order/tail refinement and radiative-field error remain to assess.',
                omissions=['fluid film','wedge boundaries','wall returns','crack/interface self-interaction','nozzle junction','electronics'])


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--jobs',type=int,default=2)
    parser.add_argument('--output',default='acoustics/WEDGE_FINITE_CRACK_GATED_RF_BENCHMARK.json')
    args=parser.parse_args()
    if not 1<=args.jobs<=2:parser.error('Use one or two workers')
    result=run(args.jobs);Path(args.output).write_text(json.dumps(result,indent=2)+'\n')
