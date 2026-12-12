"""Reproducible coherent RF check; research calculation, not an operator demo.

Run: python -m acoustics.benchmark_wedge_wall_crack_port
"""
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from threadpoolctl import threadpool_limits
from .elastic_interface import Solid
from .finite_crack_3d import prepare as crack_operator
from .wedge_crack_port import prepare as direct_field
from .wedge_wall_crack_port import prepare as wall_field,transfer,MODEL,SCOPE
from .wedge_reflected_paths import solve_paths,transmitted_reflected_green,reverse_reflected_transmitted_green
from .crack_broadband_3d import synthesize


def main():
    start=perf_counter();steel=Solid(7850,5920,3240);wedge=Solid(1050,2362.2,1100)
    args=dict(steel=steel,wedge=wedge,length_mm=1.,width_mm=.75,center_mm=[190.,0.,0.],
              normal=[2**-.5,0.,-2**-.5],length_axis=[0.,1.,0.],sources_mm=[[208.,0.,-16.]],
              polarizations=[[-.86,0.,np.sqrt(1-.86**2)]],weights=[1.],contact_geometry='cylinder',
              outer_radius_mm=200.,thickness_mm=20.)
    with threadpool_limits(limits=1):
        direct=direct_field(**args,counts=(16,12));field=wall_field(direct)
        frequencies=np.linspace(3e6,5e6,129);center=4e6
        values={k:[] for k in ('DD','DR','RD','RR')}
        for i,f in enumerate(frequencies):
            crack=crack_operator(steel,1.,.75,float(f),(12,10),tail=45,retain_matrix=False)
            result=transfer(crack,field)
            for name in values:values[name].append(result['components'][name])
            if i==64:reference=result['displacement_per_force_m_N'];reference_parts=result['components']
        check=crack_operator(steel,1.,.75,center,(16,14),tail=55,retain_matrix=False)
        basis_check=transfer(check,field)['displacement_per_force_m_N']
        fine=wall_field(direct_field(**args,counts=(24,18)))
        surface_check=transfer(check,fine)['displacement_per_force_m_N']
    delays=np.r_[direct.term_delays_s,field.reflected.term_delays_s]
    sigma=center*.25/2.355;margin=3/(2*np.pi*sigma)*1e6
    time=np.linspace(2*delays.min()*1e6-margin,2*delays.max()*1e6+margin,4097)
    density=np.exp(-.5*((frequencies-center)/sigma)**2)
    families={name:synthesize(frequencies,value,density,time) for name,value in values.items()}
    total=synthesize(frequencies,np.array(list(values.values())).sum(axis=0),density,time)
    for name,rf in [('TOTAL',total),*families.items()]:
        rf.update(model=MODEL,scope=SCOPE,path_family=name,operator_connected=False,calibration_applied=False)
    reciprocity=[]
    for mi,mo in (('P','P'),('P','T'),('T','P'),('T','T')):
        path=solve_paths(steel,wedge,args['sources_mm'][0],args['center_mm'],mi,mo)[0]
        forward=transmitted_reflected_green(wedge,steel,path,center)['displacement_per_force_m_N']
        reverse=reverse_reflected_transmitted_green(wedge,steel,path,center)
        reciprocity.append(dict(modes=[mi,mo],forward_time_us=path['time_us'],reverse_time_us=reverse['time_us'],
            time_error_us=abs(path['time_us']-reverse['time_us']),
            tensor_relative_reciprocity_error=float(np.linalg.norm(forward-reverse['displacement_per_force_m_N'].T)/np.linalg.norm(forward)),
            snell_residuals_us_per_mm=path['snell_residuals_us_per_mm']))
    report=dict(model=MODEL,scope=SCOPE,operator_connected=False,calibration_applied=False,
        geometry={k:v for k,v in args.items() if k not in ('steel','wedge')},steel=vars(steel),wedge=vars(wedge),
        numerical_controls=dict(frequencies=129,orders=[12,10],tail=45,surface_counts=[16,12]),
        checks=dict(basis_tail_refinement_relative_error=float(abs(basis_check-reference)/abs(basis_check)),
                    surface_refinement_relative_error=float(abs(surface_check-basis_check)/abs(surface_check)),
                    monostatic_DR_RD_relative_error=float(abs(reference_parts['DR']-reference_parts['RD'])/abs(reference)),
                    coherent_rf_sum_relative_error=float(np.linalg.norm(np.array(total['rf_displacement_m'])-sum(np.array(v['rf_displacement_m']) for v in families.values()))/np.linalg.norm(total['rf_displacement_m'])),
                    independent_reverse_transport=reciprocity),
        paths=field.statistics,rf=total,families=families,elapsed_seconds=perf_counter()-start)
    report['checks_passed']=bool(report['checks']['basis_tail_refinement_relative_error']<1e-3
        and report['checks']['surface_refinement_relative_error']<1e-6
        and report['checks']['monostatic_DR_RD_relative_error']<1e-10
        and report['checks']['coherent_rf_sum_relative_error']<1e-10
        and all(p['tensor_relative_reciprocity_error']<1e-10 and p['time_error_us']<1e-10 for p in reciprocity))
    path=Path(__file__).with_name('WEDGE_WALL_CRACK_BENCHMARK.json');path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(output=str(path),checks=report['checks'],elapsed_seconds=report['elapsed_seconds']),indent=2))
    if not report['checks_passed']:raise RuntimeError('Research reference checks failed; inspect stored benchmark')


if __name__=='__main__':main()
