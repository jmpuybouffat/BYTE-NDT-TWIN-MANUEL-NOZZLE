"""Reproducible finite 3D crack checks; --application tests the 4-5 MHz band.

Run: OPENBLAS_NUM_THREADS=1 python -m acoustics.benchmark_finite_crack_3d --application
These are analytical/numerical research checks, not independent measurements.
"""
import argparse
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from acoustics.elastic_interface import Solid
from acoustics.finite_crack_3d import prepare
from acoustics.finite_crack_force_port import transfer


def encoded(values):
    z=np.asarray(values).ravel()
    return [[float(v.real),float(v.imag)] for v in z]



def compare_records(records):
    comparisons=[]
    for previous,current in zip(records,records[1:]):
        if previous['frequency_hz']!=current['frequency_hz']:continue
        def wave(record,key):
            v=np.array(record[key]);return v[:,0]+1j*v[:,1]
        errors={}
        for mode in ('L','T'):
            key='backscatter_'+mode+'_vector_real_imag';a=wave(previous,key);b=wave(current,key)
            errors[mode]=float(np.linalg.norm(a-b)/np.linalg.norm(b))
        for position in ('fixed','moved'):
            key='effective_force_port_'+position+'_m_per_N';a=wave(previous,key);b=wave(current,key)
            errors['mechanical_port_'+position]=float(np.linalg.norm(a-b)/np.linalg.norm(b))
        comparisons.append(dict(frequency_hz=current['frequency_hz'],previous_orders=previous['orders'],
                                current_orders=current['orders'],previous_tail=previous['tail'],current_tail=current['tail'],
                                relative_complex_vector_changes=errors))
    return comparisons

def run(application=False,cases_override=None):
    solid=Solid(7850,5920,3240)
    cases=[(1e6,(6,6),40),(1e6,(8,8),40),(1e6,(10,10),40)]
    if application:
        cases=[(4e6,(32,24),60),(4e6,(36,28),60),
               (5e6,(40,32),40),(5e6,(44,32),40),(5e6,(44,32),55),(5e6,(44,32),75)]
    if cases_override is not None:cases=cases_override
    direction=np.array([.2,.1,-np.sqrt(.95)])
    polarization=np.array([1.,0.,1.])/np.sqrt(2)
    records=[]
    for frequency,orders,tail in cases:
        start=perf_counter()
        crack=prepare(solid,6,3,frequency,orders,tail,retain_matrix=False)
        preparation_s=perf_counter()-start
        solution=crack.solve_plane_wave(direction,direction,'L')
        fields=solution.far_field(np.array([-direction]))
        face=solution.face_residual([[0,0],[.5,.4],[-1,-.5],[1.5,0]])
        start=perf_counter()
        fixed=transfer(crack,[[0,0,-12]],[polarization],[1])
        fixed_s=perf_counter()-start
        moved=transfer(crack,[[.5,0,-12]],[polarization],[1])
        record=dict(frequency_hz=frequency,orders=list(orders),tail=tail,
                    preparation_seconds=preparation_s,prepared_single_frequency_force_port_seconds=fixed_s,
                    factor_storage_bytes=sum(v.nbytes for entry in crack.factors for v in entry),
                    backscatter_L_vector_real_imag=encoded(fields['L']),
                    backscatter_T_vector_real_imag=encoded(fields['T']),
                    interior_face_relative_max=face['relative_max'],
                    interior_face_relative_l2=face['relative_l2'],
                    effective_force_port_fixed_m_per_N=encoded([fixed['displacement_per_force_m_N']]),
                    effective_force_port_moved_m_per_N=encoded([moved['displacement_per_force_m_N']]))
        records.append(record)
        print(json.dumps(record),flush=True)
    comparisons=compare_records(records)
    return dict(model='FINITE_3D_RECTANGULAR_TRACTION_FREE_CRACK',geometry_mm=dict(length=6,width=3),
                material_example=dict(density_kg_m3=7850,longitudinal_m_s=5920,shear_m_s=3240),
                incident_unit_displacement_direction=direction.tolist(),
                quadrature_scale=1.,records=records,comparisons=comparisons,
                local_face_points_mm=[[0,0],[.5,.4],[-1,-.5],[1.5,0]],
                effective_force_port=dict(fixed_source_mm=[0,0,-12],moved_source_mm=[.5,0,-12],
                                          polarization=polarization.tolist(),force_weights=[1.],excitation_force_N=1.),
                scope='UNBOUNDED_ISOTROPIC_SOLID_NO_WEDGE_NO_WALLS_NO_ELECTRONICS',
                interpretation='Convergence at selected angles and interior points only, not a global accuracy bound.',
                operator_coupled=False,experimental_validation=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--application',action='store_true')
    parser.add_argument('--output',default='acoustics/FINITE_CRACK_3D_BENCHMARK.json')
    args=parser.parse_args();result=run(args.application)
    Path(args.output).write_text(json.dumps(result,indent=2)+'\n')
