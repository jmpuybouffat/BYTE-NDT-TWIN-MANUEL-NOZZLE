"""Reproducible wedge/contact ray checks; all wedge elastic data are examples."""
import json
from pathlib import Path
import numpy as np
from .elastic_interface import Solid
from .wedge_paths import planar_path,cylinder_paths,transmitted_green,incident_angle_deg


def run():
    steel=Solid(7850,5920,3240)
    wedge=Solid(1050,2362.2,1100)
    cases=[]
    for mode in ('P','T'):
        path=cylinder_paths(steel,[208,0,-10],[190,0,5],wedge.longitudinal,mode=mode,wedge_solid=wedge)[0]
        green=transmitted_green(wedge,steel,path,4e6)
        array=green['displacement_per_force_m_N']
        cases.append(dict(path=path,green_real_m_N=array.real.tolist(),green_imag_m_N=array.imag.tolist(),
                          minimum_leg_wavelengths=green['minimum_leg_wavelengths']))
    comparisons=[]
    span=8*np.tan(np.deg2rad(incident_angle_deg(45,2362.2,3240)))+10
    for radius,wall in ((200,20),(80,12)):
        for lateral in (0,4):
            curved=cylinder_paths(steel,[radius+8,lateral,0],[radius-10,0,span],2362.2,
                                  outer_radius_mm=radius,thickness_mm=wall)[0]
            plane=planar_path(steel,[lateral,0,-8],[0,span,10],2362.2)
            delta=curved['time_us']-plane['time_us']
            comparisons.append(dict(radius_mm=radius,wall_mm=wall,source_height_mm=8,target_depth_mm=10,
                                    nominal_central_steel_shear_deg=45,source_lateral_mm=lateral,target_axial_mm=float(span),
                                    incidence_difference_steel_deg=curved['refracted_deg']-plane['refracted_deg'],
                                    one_way_time_difference_ns=delta*1000,
                                    round_trip_phase_difference_deg_at_5MHz=360*5*2*delta))
    return dict(model='WEDGE_POINT_TO_CYLINDRICAL_STEEL_SINGLE_TRANSMISSION_RAY',
                reused_root_reference=dict(file='LSB941_US_DEMO_PART1_ACTIVE_SCAN_B006.py',
                                           function='rexolite_incident_angle_deg',
                                           working_wedge_longitudinal_m_s=2362.2,root_steel_shear_m_s=3230,
                                           nominal_shear_45_incidence_deg=incident_angle_deg(45,2362.2,3230)),
                wedge_example=dict(density_kg_m3=1050,longitudinal_m_s=2362.2,shear_m_s=1100,
                                   status='DECLARED_EXAMPLE_NOT_CERTIFIED_REXOLITE_ELASTIC_DATA'),
                steel_example=dict(density_kg_m3=7850,longitudinal_m_s=5920,shear_m_s=3240),
                pipe_example=dict(outer_radius_mm=200,thickness_mm=20),frequency_hz=4e6,cases=cases,
                curvature_comparisons_declared_example=comparisons,
                contact='PERFECTLY_BONDED_LOCAL_INTERFACE_NO_COUPLANT_FILM',
                operator_connected=False,rf_connected=False,
                omissions=['finite commercial wedge boundaries','couplant film','attenuation','aperture','nozzle junction','received crack RF'])


if __name__=='__main__':
    destination=Path(__file__).with_name('WEDGE_PATHS_BENCHMARK.json')
    destination.write_text(json.dumps(run(),indent=2)+'\n')
    print(destination)
