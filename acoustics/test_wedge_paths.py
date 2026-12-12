import unittest
import numpy as np
from acoustics.elastic_interface import Solid
from acoustics.wedge_paths import incident_angle_deg,planar_path,cylinder_paths,transmitted_green


class WedgePathTests(unittest.TestCase):
    steel=Solid(7850,5920,3240)

    def test_root_snell_pair_and_no_silent_critical_clipping(self):
        # Root engine's stated working Rexolite value and its own steel speed.
        expected=np.rad2deg(np.arcsin(2.3622/3.23*np.sin(np.pi/4)))
        self.assertAlmostEqual(incident_angle_deg(45,2362.2,3230),expected,places=12)
        with self.assertRaises(ValueError):incident_angle_deg(80,4000,2000)

    def test_planar_analytic_snell_45_degree_target(self):
        alpha=np.deg2rad(incident_angle_deg(45,2362.2,3240));h=8.;depth=10.
        span=h*np.tan(alpha)+depth
        r=planar_path(self.steel,[0,0,-h],[span,0,depth],2362.2)
        np.testing.assert_allclose(r['entry_mm'],[h*np.tan(alpha),0,0],atol=1e-11)
        self.assertAlmostEqual(r['refracted_deg'],45,places=10)
        self.assertLess(r['snell_residual_us_per_mm'],1e-12)
        self.assertAlmostEqual(r['time_us'],h/(2.3622*np.cos(alpha))+depth/(3.24*np.cos(np.pi/4)),places=11)

    def test_identical_media_straight_ray_and_minimum(self):
        source=np.array([-3.,2.,-8.]);target=np.array([9.,-4.,10.])
        r=planar_path(self.steel,source,target,3240)
        np.testing.assert_allclose(r['entry_mm'],source+(target-source)*8/18,atol=1e-11)
        self.assertAlmostEqual(r['time_us'],np.linalg.norm(target-source)/3.24,places=11)
        q=np.array(r['entry_mm'])
        for dx in (-.1,.1):
            trial=q+np.array([dx,0,0]);time=(np.linalg.norm(trial-source)+np.linalg.norm(target-trial))/3.24
            self.assertGreater(time,r['time_us'])

    def test_local_transmission_includes_energy_and_evanescent_conversion(self):
        wedge=Solid(1050,2362.2,1100)  # Explicit example, not certified Rexolite.
        alpha=np.deg2rad(incident_angle_deg(45,2362.2,3240));span=8*np.tan(alpha)+10
        r=planar_path(self.steel,[0,0,-8],[span,0,10],2362.2,wedge_solid=wedge)
        interface=r['transmission']['interface']
        self.assertAlmostEqual(interface['energy_sum'],1,places=10)
        self.assertTrue(interface['channels']['T_P']['evanescent'])
        self.assertGreater(interface['channels']['T_SV']['energy_fraction'],0)

    def test_cylinder_radial_and_plane_limit(self):
        r=cylinder_paths(self.steel,[208,0,0],[190,0,0],2362.2)
        self.assertEqual(len(r),1)
        np.testing.assert_allclose(r[0]['entry_mm'],[200,0,0],atol=1e-10)
        self.assertAlmostEqual(r[0]['time_us'],8/2.3622+10/3.24,places=10)
        # Axial offset alone keeps the meridional plane; cylinder entry remains
        # on its fixed normal generator, giving the same Fermat path as a plane.
        r=cylinder_paths(self.steel,[208,0,-10],[190,0,5],2362.2)[0]
        p=planar_path(self.steel,[0,-10,-8],[0,5,10],2362.2)
        self.assertAlmostEqual(r['time_us'],p['time_us'],places=9)
        self.assertLess(r['snell_residual_us_per_mm'],1e-9)

    def test_cylinder_three_dimensional_stationarity(self):
        a=np.deg2rad(4)
        paths=cylinder_paths(self.steel,[208,0,-10],[190*np.cos(a),190*np.sin(a),5],2362.2)
        self.assertTrue(paths)
        r=paths[0];self.assertLess(r['stationarity_residual_us_per_mm'],1e-9)
        self.assertLess(r['snell_residual_us_per_mm'],1e-9)
        q=np.array(r['entry_mm']);angle=np.arctan2(q[1],q[0]);z=q[2]
        source=np.array(r['source_mm']);target=np.array(r['target_mm'])
        for arc,dz in ((.01,0),(-.01,0),(0,.01),(0,-.01)):
            phi=angle+arc/200;trial=np.array([200*np.cos(phi),200*np.sin(phi),z+dz])
            time=np.linalg.norm(trial-source)/2.3622+np.linalg.norm(target-trial)/3.24
            self.assertGreater(time,r['time_us'])

    def test_transmitted_green_identical_media_planar_and_curved(self):
        s=self.steel;f=4e6
        cases=[(np.array([-3.,2.,-8.]),np.array([9.,-4.,10.]),False),
               (np.array([208.,0.,-10.]),np.array([190.,5.,4.]),True)]
        for source,target,curved in cases:
            path=(cylinder_paths(s,source,target,s.longitudinal,mode='P')[0] if curved else
                  planar_path(s,source,target,s.longitudinal,mode='P'))
            value=transmitted_green(s,s,path,f)['displacement_per_force_m_N']
            delta=(target-source)*.001;distance=np.linalg.norm(delta);direction=delta/distance
            expected=np.outer(direction,direction)*np.exp(2j*np.pi*f*distance/s.longitudinal)/(4*np.pi*s.density*s.longitudinal**2*distance)
            self.assertLess(np.linalg.norm(value-expected)/np.linalg.norm(expected),1e-9)

    def test_wedge_transmission_phase_and_spreading_are_frequency_coherent(self):
        wedge=Solid(1050,2362.2,1100)
        path=cylinder_paths(self.steel,[208,0,-10],[190,0,5],2362.2,mode='T')[0]
        one=transmitted_green(wedge,self.steel,path,4e6)['displacement_per_force_m_N']
        two=transmitted_green(wedge,self.steel,path,5e6)['displacement_per_force_m_N']
        expected=one*np.exp(2j*np.pi*1e6*path['time_us']*1e-6)
        self.assertLess(np.linalg.norm(two-expected)/np.linalg.norm(expected),1e-12)
        self.assertGreater(np.linalg.norm(one),0)

    def test_guards(self):
        with self.assertRaises(ValueError):planar_path(self.steel,[0,0,8],[0,0,10],2362.2)
        with self.assertRaises(ValueError):cylinder_paths(self.steel,[199,0,0],[190,0,0],2362.2)
