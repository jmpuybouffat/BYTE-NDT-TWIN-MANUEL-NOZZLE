"""Full 6 x 3 mm operator case at 4 MHz, with surface refinement.

Run python -m acoustics.benchmark_wall_fullsize. This checks one frequency;
it is not a broadband/latency claim for this full-size case.
"""
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from threadpoolctl import threadpool_limits
from .elastic_interface import Solid
from .dossier_crack import frame
from .wedge_crack_port import prepare as direct,transfer as direct_transfer
from .wedge_wall_crack_port import prepare,transfer
from .crack_operator_cache import get_or_prepare


def main():
    solid=Solid(7850,5920,3240);wedge=Solid(1050,2362.2,1100)
    n,u=frame(-50,0,45,0);az=np.deg2rad(-50.)
    args=dict(steel=solid,wedge=wedge,length_mm=6,width_mm=3,
        center_mm=[190*np.cos(az),190*np.sin(az),-90.],normal=n,length_axis=u,
        sources_mm=[[133.6998228148002,-159.33724416874742,-104.81317789060958]],
        polarizations=[[-.5507851566905766,.6564001892335595,.515533221765081]],
        weights=[1],contact_geometry='cylinder',outer_radius_mm=200.,thickness_mm=20.)
    with threadpool_limits(limits=1):
        start=perf_counter();d=direct(**args,counts=(48,36));field=prepare(d);prepared=perf_counter()-start
        crack,hit=get_or_prepare(solid,6,3,4e6,(40,30),tail=55)
        result=transfer(crack,field);dd=direct_transfer(crack,d)['displacement_per_force_m_N']
        refined=transfer(crack,prepare(direct(**args,counts=(64,48))))
    checks=dict(direct_unchanged_relative_error=float(abs(result['components']['DD']-dd)/abs(dd)),
        surface_refinement_relative_error=float(abs(result['displacement_per_force_m_N']-refined['displacement_per_force_m_N'])/abs(refined['displacement_per_force_m_N'])),
        DR_RD_relative_error=float(abs(result['components']['DR']-result['components']['RD'])/abs(result['displacement_per_force_m_N'])))
    report=dict(model=result['model'],frequency_hz=4e6,length_mm=6,width_mm=3,
        geometry={k:np.asarray(v).tolist() if isinstance(v,np.ndarray) else v for k,v in args.items() if k not in ('steel','wedge')},
        steel=vars(solid),wedge=vars(wedge),surface_counts=[48,36],refined_surface_counts=[64,48],orders=[40,30],tail=55,
        cache_hit=hit,field_preparation_seconds=prepared,components={k:dict(real=v.real,imag=v.imag) for k,v in result['components'].items()},
        checks=checks,scope=result['scope'],operator_connected=False,calibration_applied=False)
    report['checks_passed']=all(value<1e-8 for value in checks.values())
    Path(__file__).with_name('WEDGE_WALL_FULLSIZE_CHECK.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(checks,indent=2))
    if not report['checks_passed']:raise RuntimeError('Full-size research reference check failed')


if __name__=='__main__':main()
