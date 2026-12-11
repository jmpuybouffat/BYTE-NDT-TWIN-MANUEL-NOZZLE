"""Declared-material 3D ray benchmark; no experimental reference data."""
import json
from pathlib import Path
from elastic_interface import Solid
from cylindrical_elastic_3d import trace

solid=Solid(7850,5920,3240)
cases=[]
for angle in (20,45):
    for heading in (0,30,60,90):
        result=trace(solid,angle_deg=angle,heading_deg=heading,max_reflections=2)
        first=result['segments'][0]
        reflected=[s for s in result['segments'] if len(s['history'])==1]
        summary=dict(launch_angle_deg=angle,heading_deg=heading,
            first_wall_time_us=first['end_time_us'],first_wall_point_mm=first['end_mm'],
            outgoing_modes=[dict(mode=s['mode'],energy_fraction=s['energy_fraction'],
                incidence_deg=s['history'][0]['incidence_deg'],
                converted_p_evanescent=s['history'][0]['converted_p_evanescent']) for s in reflected],
            energy_error=abs(result['terminal_energy']+result['discarded_energy']-1))
        cases.append(summary)
        print(json.dumps(summary))
Path(__file__).with_name('CYLINDER_3D_BENCHMARK.json').write_text(json.dumps(dict(
    material_SI=vars(solid),geometry=dict(outer_radius_mm=200,thickness_mm=20,length_mm=800),
    model='Exact cylindrical intersections with local planar elastic free reflection',
    independent_measurements=False,receiver_signal_computed=False,cases=cases),indent=2)+'\n')
