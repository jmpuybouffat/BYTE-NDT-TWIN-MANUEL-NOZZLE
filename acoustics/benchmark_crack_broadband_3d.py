"""Offline 4 MHz finite-crack broadband reference, no production RF substitution.

OPENBLAS_NUM_THREADS=1 python -m acoustics.benchmark_crack_broadband_3d --jobs 2
This declared 1 MHz FWHM analytic-force pulse is not a measured MWB response.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor,as_completed
import json
import hashlib
import os
import tempfile
from pathlib import Path
from time import perf_counter
import math
import numpy as np
from acoustics.elastic_interface import Solid
from acoustics.finite_crack_3d import prepare
from acoustics.finite_crack_force_port import transfer_global
from acoustics.crack_broadband_3d import synthesize


# Cache completed frequencies atomically; a failed last point must not discard
# the preceding long solves. Hash all relevant source files and the benchmark
# declaration, so changed physics/settings cannot silently reuse old transfers.
_SOURCE_FILES=(Path(__file__),)+tuple(Path(__file__).with_name(name) for name in
    ('finite_crack_3d.py','finite_crack_force_port.py','green_traction.py','crack_traction_3d.py','spectral_crack_2d.py','elastic_interface.py'))
_CACHE_REVISION=hashlib.sha256(b''.join(p.read_bytes() for p in _SOURCE_FILES)).hexdigest()
_CACHE_DIR=Path(tempfile.gettempdir())/'byte_ndt_3d_band_cache'


def states():
    a=math.radians(10);c=math.cos(a);s=math.sin(a)
    return [dict(name='reference',source=[0,0,-8],normal=[0,0,1],axis=[1,0,0]),
            dict(name='source_x_minus_0_5_mm',source=[-.5,0,-8],normal=[0,0,1],axis=[1,0,0]),
            dict(name='source_x_plus_0_5_mm',source=[.5,0,-8],normal=[0,0,1],axis=[1,0,0]),
            dict(name='flaw_rotation_x_plus_10_deg',source=[0,0,-8],normal=[0,-s,c],axis=[1,0,0]),
            dict(name='flaw_rotation_y_plus_10_deg',source=[0,0,-8],normal=[s,0,c],axis=[c,0,-s]),
            dict(name='flaw_rotation_z_plus_10_deg',source=[0,0,-8],normal=[0,0,1],axis=[c,s,0])]


def frequency_case(frequency):
    _CACHE_DIR.mkdir(parents=True,exist_ok=True)
    cache=_CACHE_DIR/(_CACHE_REVISION+'_'+str(int(frequency))+'.json')
    if cache.exists():
        saved=json.loads(cache.read_text())
        if saved.get('cache_revision')==_CACHE_REVISION and saved.get('frequency_hz')==frequency:
            saved['loaded_from_cache']=True
            return saved
    solid=Solid(7850,5920,3240);kT=2*np.pi*frequency/solid.shear
    orders=(2*math.ceil((kT*.003+15)/2),2*math.ceil((kT*.0015+17)/2))
    start=perf_counter();crack=prepare(solid,6,3,float(frequency),orders,tail=55,retain_matrix=False)
    preparation=perf_counter()-start;pol=[2**-.5,0,2**-.5];values=[];durations=[]
    for state in states():
        start=perf_counter()
        result=transfer_global(crack,[0,0,0],state['normal'],state['axis'],[state['source']],[pol],[1.])
        values.append([result['displacement_per_force_m_N'].real,result['displacement_per_force_m_N'].imag])
        durations.append(perf_counter()-start)
    record=dict(frequency_hz=float(frequency),orders=list(orders),tail=55,quadrature_scale=1.,
                preparation_seconds=preparation,transfer_m_per_N_real_imag_by_state=values,
                prepared_state_evaluation_seconds=durations,cache_revision=_CACHE_REVISION,loaded_from_cache=False)
    temporary=cache.with_suffix('.'+str(os.getpid())+'.tmp')
    temporary.write_text(json.dumps(record))
    os.replace(temporary,cache)
    return record


def run(jobs=2):
    f=np.linspace(3e6,5e6,33);start=perf_counter();records=[]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        pending={pool.submit(frequency_case,float(value)):value for value in f}
        for future in as_completed(pending):
            record=future.result();records.append(record)
            print(json.dumps(dict(completed=len(records),total=len(f),frequency_hz=record['frequency_hz'],
                                  preparation_seconds=record['preparation_seconds'])),flush=True)
    records.sort(key=lambda r:r['frequency_hz'])
    density=np.exp(-.5*((f-4e6)/(1e6/2.355))**2)
    time=np.linspace(0,7,561);captures=[]
    for index,state in enumerate(states()):
        values=np.array([r['transfer_m_per_N_real_imag_by_state'][index] for r in records])
        out=synthesize(f,values[:,0]+1j*values[:,1],density,time)
        out.update(state=state,force_polarization=[2**-.5,0,2**-.5],length_mm=6,width_mm=3)
        captures.append(out)
    return dict(schema='BYTE_NDT_FINITE_3D_BROADBAND_RESEARCH_V1',center_frequency_hz=4e6,
                excitation_density_fwhm_hz=1e6,frequency_min_hz=float(f[0]),frequency_max_hz=float(f[-1]),
                material_example=dict(density_kg_m3=7850,longitudinal_m_s=5920,shear_m_s=3240),
                excitation='DECLARED_UNIT_ANALYTIC_INTERNAL_FORCE_NOT_MEASURED_PROBE',
                elapsed_seconds=perf_counter()-start,frequency_controls=records,captures=captures,
                operator_connected=False,calibration_applied=False,experimental_validation=False,
                omissions=['wedge','coupling layer','pipe walls','nozzle junction','electronics','anisotropy'],
                limitation='Offline broadband finite crack proof. Frequency-grid refinement and production probe/wall coupling remain required.')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--jobs',type=int,default=2)
    parser.add_argument('--output',default='acoustics/FINITE_CRACK_3D_BROADBAND_BENCHMARK.json')
    args=parser.parse_args()
    if not 1<=args.jobs<=2:parser.error('Use one or two workers')
    result=run(args.jobs);Path(args.output).write_text(json.dumps(result,indent=2)+'\n')
