"""Declared demonstration geometry; propagation timings, never echo amplitudes."""
import json,math
from pathlib import Path
import numpy as np
from elastic_interface import Solid
from reflected_paths import solve_paths, reciprocal_pair

solid=Solid(7850,5920,3240)
a=math.radians(-50);radial=np.array([math.cos(a),math.sin(a),0.])
source=200*radial+np.array([0.,0.,-98.]);target=190*radial+np.array([0.,0.,-90.])
beam=-math.cos(math.pi/4)*radial+np.array([0.,0.,math.sin(math.pi/4)])
results=[]
for mode_out in ('T','P'):
    for path in solve_paths(solid,source,target,mode_in='T',mode_out=mode_out):
        pair=reciprocal_pair(solid,path)
        off_axis=math.degrees(math.acos(np.clip(np.dot(beam,path['directions'][0]),-1,1)))
        results.append(dict(outward_modes=path['modes'],return_modes=pair['reverse']['modes'],
            round_trip_time_us=pair['round_trip_time_us'],one_way_time_us=path['time_us'],
            incidence_deg=path['incidence_deg'],outgoing_deg=path['outgoing_deg'],
            reflection_mm=path['reflection_mm'],departure_from_nominal_beam_deg=off_axis,
            local_interface_energy_fraction=path['interface_coefficient']['energy_fraction'],
            time_reciprocity_error_us=pair['time_reciprocity_error_us'],
            comment='Not a predicted received echo: finite-flaw scattering, aperture radiation and reception remain required'))
report=dict(material_SI=vars(solid),geometry=dict(outer_radius_mm=200,thickness_mm=20),
    source_mm=source.tolist(),target_mm=target.tolist(),nominal_probe_angle_deg=45,
    direct_T_center_round_trip_us=2*np.linalg.norm(target-source)/3.24,
    computed_echo_amplitudes=False,cases=results)
Path(__file__).with_name('REFLECTED_PATHS_BENCHMARK.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
