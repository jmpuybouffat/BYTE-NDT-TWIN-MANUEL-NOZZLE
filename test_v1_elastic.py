"""Independent physical limits and numerical/provenance checks for the V1 port."""
import unittest
import numpy as np
from acoustics.elastic_interface import Solid,solve,wave
from acoustics.wedge_paths import planar_path,transmitted_green
from v1_physics.propagation import green,coefficients,boundary_fields
from v1_physics.engine import setup,surface_spectrum,calculate

CONFIG=dict(steel_density=7850,steel_longitudinal=5920,wedge_density=1050,wedge_longitudinal=2362.2,wedge_shear=1100,wedge_source_height=8)
DATA=dict(stage='R100',front_mm=208,nominal_angle_deg=45,frequency_MHz=4,velocity_m_s=3240,aperture_order=3,angular_order=64,axial_order=12,field=False)

class ElasticV1(unittest.TestCase):
    steel=Solid(7850,5920,3240);wedge=Solid(1050,2362.2,1100)

    def test_batched_green_matches_existing_independent_fermat_port(self):
        sources=np.array([[-10,0,-8],[-11,1,-7.]])
        pols=np.array([[.5,0,np.sqrt(.75)]]*2);targets=np.array([[20,0,50],[30,2,70.]])
        for mode in ('P','T'):
            u,time,d=green(self.steel,self.wedge,sources,pols,targets,mode)
            for i,target in enumerate(targets):
                for j,source in enumerate(sources):
                    path=planar_path(self.steel,source,target,self.wedge.longitudinal,mode)
                    expected=transmitted_green(self.wedge,self.steel,path,4e6)['displacement_per_force_m_N']@pols[j]
                    np.testing.assert_allclose(u[i,j]*np.exp(2j*np.pi*4e6*time[i,j]),expected,rtol=2e-10,atol=1e-27)
                    self.assertAlmostEqual(time[i,j]*1e6,path['time_us'],places=9)

    def test_interface_channels_against_independent_scalar_boundary_solver(self):
        for second in (None,self.wedge,Solid(1180,2730,1350)):
            for mode in ('P','SV','SH'):
                for deg in (0,15,35,60,78):
                    c,*_=coefficients(self.steel,second,mode,np.array(np.radians(deg)))
                    reference=solve(self.steel,mode,deg,second,4e6)
                    keys=['R_SH'] if mode=='SH' else ['R_P','R_SV']
                    if second:keys+=['T_SH'] if mode=='SH' else ['T_P','T_SV']
                    expected=[complex(reference['channels'][key]['real'],reference['channels'][key]['imag']) for key in keys]
                    np.testing.assert_allclose(c,expected,rtol=1e-12,atol=1e-12)
                    self.assertAlmostEqual(reference['energy_sum'],1,places=10)

    def test_free_surface_total_traction_zero_for_oblique_vector_loads(self):
        n=np.array([[0,0,1.],[.6,0,.8]])
        angle=.4;tangent=np.array([[1,0,0.],[.8,0,-.6]])
        d=(np.cos(angle)*n+np.sin(angle)*tangent)[:,None,:]
        for mode in ('P','T'):
            u=d.copy() if mode=='P' else np.cross(d,np.array([0,1,0]))+.3*np.array([0,1,0])
            ui,ti,ut,tt=boundary_fields(self.steel,None,d,u,n,mode)
            self.assertLess(np.linalg.norm(tt)/np.linalg.norm(ti),1e-12)

    def test_same_solid_boundary_produces_zero_scattering(self):
        n=np.array([[0,0,1.]])
        d=np.array([[[.6,0,.8]]]);u=np.array([[[.3,.4,.7]]])
        # P displacement must align with its ray, T must be perpendicular.
        for mode,pol in [('P',d),('T',np.cross(d,[0,1,0]))]:
            ui,ti,ut,tt=boundary_fields(self.steel,self.steel,d,pol,n,mode)
            np.testing.assert_allclose(ui,ut,rtol=1e-12,atol=1e-12)
            np.testing.assert_allclose(ti,tt,rtol=1e-12,atol=1e-8)

    def test_source_splitting_preserves_complex_displacement(self):
        p=np.array([[-10,0,-8.]])
        a,t,_=green(self.steel,self.wedge,p,[[0,0,1]],[[20,0,50]],'T')
        b,tb,_=green(self.steel,self.wedge,p.repeat(2,axis=0),[[0,0,1]]*2,[[20,0,50]],'T')
        np.testing.assert_allclose((a*np.exp(2j*np.pi*4e6*t)[...,None]).sum(axis=1),(b*np.exp(2j*np.pi*4e6*tb)[...,None]).mean(axis=1),rtol=1e-12,atol=1e-30)

    def test_fermat_source_height_changes_travel_not_declared_clock(self):
        a=setup(DATA,CONFIG);b=setup(DATA,{**CONFIG,'wedge_source_height':12})
        _,ta,_=green(a['steel'],a['wedge'],a['sources'],a['pols'],[[270,0,70]],'T')
        _,tb,_=green(b['steel'],b['wedge'],b['sources'],b['pols'],[[270,0,70]],'T')
        self.assertGreater(np.mean(tb),np.mean(ta))
        self.assertEqual(setup({**DATA,'clock_delay_us':20},CONFIG)['height'],a['height'])

    def test_received_rf_is_coherent_and_envelope_matches_analytic_signal(self):
        q=calculate(DATA,CONFIG)
        z=np.array(q['rf_displacement_m'])+1j*np.array(q['analytic_imag_displacement_m'])
        np.testing.assert_allclose(abs(z),q['envelope_displacement_m'],rtol=1e-14,atol=1e-30)
        total=sum(np.array(v['rf_displacement_m']) for v in q['contributions'].values())
        np.testing.assert_allclose(total,q['rf_displacement_m'],rtol=1e-10,atol=1e-26)
        np.testing.assert_array_equal(q['contributions']['PT']['rf_displacement_m'],q['contributions']['TP']['rf_displacement_m'])
        self.assertGreater(q['tt_peak_displacement_m'],0)
        self.assertFalse(q['instrument_qualification'])
        self.assertIn('FERMAT',q['wedge_delay_basis'])

    def test_invalid_quadrature_or_aperture_rejected(self):
        for change in ({'aperture_order':0},{'frequency_count':17},{'axial_order':1000},{'front_mm':float('nan')},{'nominal_angle_deg':0}):
            with self.assertRaises(ValueError):calculate({**DATA,**change},CONFIG)

if __name__=='__main__':unittest.main()
