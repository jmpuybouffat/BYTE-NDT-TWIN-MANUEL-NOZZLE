"""Reproducible bounded elastic received-displacement example, no user data."""
import json,math
from pathlib import Path
import numpy as np
from elastic_interface import Solid
from born_density_port import prepare_port, synthesize, transfer


def aperture(count):
    n=np.array([-2**-.5,0,2**-.5]);u=np.array([0,1,0.]);v=np.cross(n,u)
    center=np.array([195.,0.,-100.]);grid=(np.arange(count)+.5)/count-.5
    points=np.array([center+.4*a*u+.4*b*v for a in grid for b in grid])
    return points,np.tile(v,(len(points),1)),np.ones(len(points))/len(points)


def run():
    solid=Solid(7850,5920,3240);target=[190.,0.,-90.]
    points,polarization,weights=aperture(5)
    port=prepare_port(solid,points,polarization,weights,target)
    direct_port=prepare_port(solid,points,polarization,weights,target,reflections=False)
    frequencies=np.linspace(2e6,6e6,257);excitation=np.exp(-.5*((frequencies-4e6)/(.425e6))**2);time=np.linspace(0,30,1501)
    total=synthesize(port,frequencies,excitation,time)
    direct=synthesize(direct_port,frequencies,excitation,time)
    convergence=[]
    for count in (3,5,7):
        pts,pol,w=aperture(count)
        q=prepare_port(solid,pts,pol,w,target)
        value=transfer(q,4e6)['displacement_per_force_m_N']
        convergence.append(dict(aperture_quadrature=count,real_m_N=value.real,imag_m_N=value.imag))
    v5=complex(convergence[1]['real_m_N'],convergence[1]['imag_m_N']);v7=complex(convergence[2]['real_m_N'],convergence[2]['imag_m_N'])
    error=abs(v5-v7)/abs(v7)
    report=dict(material_SI=vars(solid),geometry=dict(outer_radius_mm=200,thickness_mm=20),
        source=dict(type='EFFECTIVE_BODY_FORCE_APERTURE_INSIDE_SOLID_NOT_MWB_WEDGE',center_mm=[195,0,-100],width_mm=.4,height_mm=.4,force_analytic_peak_N=1,points=25),
        target=dict(center_mm=target,radius_mm=.02,density_contrast_fraction=.01,lame_moduli_contrast=0,model='POINT_BORN_DENSITY_ONLY'),
        direct=direct,total=total,convergence=convergence,relative_complex_transfer_change_5_to_7=error,
        independent_measurements=False,operator_nozzle_signal_connected=False,
        exclusions=['Finite crack/missing fusion','Wedge/electronics','Branch junction','Multiple wall reflections','Caustics','Finite-size density-inclusion form factor','Stiffness contrast'])
    assert error<.01,error
    assert total['minimum_reflected_leg_wavelengths']>3
    assert not np.allclose(total['rf_displacement_m'],direct['rf_displacement_m'],rtol=.001,atol=0)
    Path(__file__).with_name('BORN_PORT_BENCHMARK.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'peak_displacement_total_m':max(total['envelope_displacement_m']),'peak_displacement_direct_m':max(direct['envelope_displacement_m']),'relative_complex_transfer_change_5_to_7':error,'minimum_ray_leg_wavelengths':total['minimum_reflected_leg_wavelengths']}))
    return report

if __name__=='__main__':run()
