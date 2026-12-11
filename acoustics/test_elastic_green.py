import math
import unittest
import numpy as np
from elastic_interface import Solid
from elastic_green import direct_green, reflected_green, reflected_green_geometry
from reflected_paths import solve_paths, reciprocal_pair
from born_density_port import prepare_port, transfer, synthesize

S=Solid(7850,5920,3240)

class GreenAndReception(unittest.TestCase):
    def test_static_kelvin_and_small_frequency(self):
        r=.01;rho=S.density;mu=rho*S.shear**2;lam=rho*(S.longitudinal**2-2*S.shear**2);nu=lam/(2*(lam+mu))
        expected=((3-4*nu)*np.eye(3)+np.diag([0,0,1]))/(16*math.pi*mu*(1-nu)*r)
        np.testing.assert_allclose(direct_green(S,[0,0,0],[0,0,10],0),expected,rtol=1e-13)
        np.testing.assert_allclose(direct_green(S,[0,0,0],[0,0,10],.001),expected,rtol=1e-6)

    def test_direct_far_field_and_rotation(self):
        f=4e6;r=1.;d=np.array([0,0,1.]);w=2*np.pi*f
        expected=(np.outer(d,d)*np.exp(1j*w*r/S.longitudinal)/S.longitudinal**2+(np.eye(3)-np.outer(d,d))*np.exp(1j*w*r/S.shear)/S.shear**2)/(4*np.pi*S.density*r)
        np.testing.assert_allclose(direct_green(S,[0,0,0],[0,0,1000],f),expected,rtol=.001)
        rotation=np.array([[0,0,1],[0,1,0],[-1,0,0]])
        np.testing.assert_allclose(direct_green(S,[0,0,0],[1000,0,0],f),rotation@direct_green(S,[0,0,0],[0,0,1000],f)@rotation.T,rtol=1e-13,atol=1e-25)

    def test_reflected_green_reciprocity(self):
        source=[195,0,-100];target=[190,2,-90]
        for mi in ('P','T'):
            for mo in ('P','T'):
                path=solve_paths(S,source,target,mi,mo)[0];pair=reciprocal_pair(S,path)
                forward=reflected_green(S,path,4e6);reverse=reflected_green(S,pair['reverse'],4e6)
                np.testing.assert_allclose(forward,reverse.T,rtol=1e-8,atol=1e-23)

    def test_flat_limit_green_amplitude(self):
        # At normal incidence the convex-wall spreading tends to plane image spreading.
        for mode,speed in [('P',S.longitudinal),('T',S.shear)]:
            r=1e7;path=solve_paths(S,[r,0,0],[r-10,0,0],mode,mode,outer_radius_mm=r,thickness_mm=20)[0]
            tensor=reflected_green_geometry(S,path,outer_radius_mm=r)
            expected=1/(4*np.pi*S.density*speed**2*.03)
            measured=tensor[0,0] if mode=='P' else tensor[2,2]
            self.assertAlmostEqual(measured.real/expected,1,places=5)

    def test_point_born_scaling_and_coherent_pair_sum(self):
        port=prepare_port(S,[[195,0,-100]],[[2**-.5,0,2**-.5]], [1],[190,0,-90],reflections=False)
        a=transfer(port,4e6);b=transfer(port,4e6,density_contrast_fraction=.02);c=transfer(port,4e6,radius_mm=.01)
        self.assertAlmostEqual(abs(b['displacement_per_force_m_N']/a['displacement_per_force_m_N']),2,places=12)
        self.assertAlmostEqual(abs(c['displacement_per_force_m_N']/a['displacement_per_force_m_N']),1/8,places=12)
        self.assertAlmostEqual(abs(sum(a['pairs'].values())-a['displacement_per_force_m_N']),0,places=28)
        frequencies=np.linspace(2e6,6e6,257);weights=np.exp(-.5*((frequencies-4e6)/(.425e6))**2)
        result=synthesize(port,frequencies,weights,np.linspace(0,20,1201))
        self.assertTrue(np.isfinite(result['rf_displacement_m']).all())
        with self.assertRaises(ValueError):transfer(port,4e6,radius_mm=1)
        negative=transfer(port,4e6,density_contrast_fraction=-.01)
        self.assertAlmostEqual(abs(negative['displacement_per_force_m_N']+a['displacement_per_force_m_N']),0,places=28)
        with self.assertRaises(ValueError):prepare_port(S,[[195,0,0]],[[1,0,0]],[1],[-190,0,0])
        with self.assertRaises(ValueError):synthesize(port,[3e6,4e6,5e6],[1,1,1],[0,10])

    def test_reflected_pair_coherence(self):
        port=prepare_port(S,[[195,0,-100]],[[2**-.5,0,2**-.5]],[1],[190,0,-90])
        a=transfer(port,4e6)
        self.assertIn('R_TP|R_PT',a['pairs'])
        self.assertLess(abs(sum(a['pairs'].values())-a['displacement_per_force_m_N']),1e-25)
        self.assertGreater(a['minimum_reflected_leg_wavelengths'],3)

if __name__=='__main__':unittest.main()
