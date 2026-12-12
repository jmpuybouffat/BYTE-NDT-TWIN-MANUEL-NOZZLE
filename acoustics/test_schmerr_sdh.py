import unittest
import numpy as np
from scipy.integrate import quad
from acoustics.elastic_interface import Solid
from acoustics.schmerr_sdh import (A,B,beam,integrated_squared_beam,fluid_transmission,
    fourier_positive,wiener,kirchhoff_amplitude,inverse_positive_spectrum,system_function,bonded_beam)

class SchmerrSDH(unittest.TestCase):
    solid=Solid(2750,6416,3163)

    def test_fft_sign_normalization_and_roundtrip(self):
        n=1000;dt=.01;t=np.arange(n)*dt
        signal=np.cos(2*np.pi*5*t+.3)
        spectrum=fourier_positive(signal,dt)
        self.assertAlmostEqual(abs(spectrum[50]),5,places=12)
        self.assertAlmostEqual(np.angle(spectrum[50]),-.3,places=12)
        actual=inverse_positive_spectrum(spectrum[:200],dt,n,0)
        np.testing.assert_allclose(actual,signal,atol=5e-14)

    def test_flat_normal_incidence_matches_collapsed_gaussians(self):
        f=np.array([3.,4.,5.]);y=np.array([-5.,0.,5.]);r=6.35
        t=2*1484/(1484+2.75*6416)
        self.assertAlmostEqual(fluid_transmission(1484,1,self.solid,0,'P').real,t)
        actual=beam(f,y,solid=self.solid)
        zr=np.pi*1000*r*r*f/1484
        distance=50.8+6416/1484*25.4
        denominator=1+1j*B[:,None]*distance/zr
        expected=t*np.sum(A[:,None,None]/denominator[:,None,:]*
            np.exp(-B[:,None,None]*y[None,:,None]**2/(r*r*denominator[:,None,:])),axis=0)
        np.testing.assert_allclose(actual,expected,rtol=1e-12,atol=1e-14)
        np.testing.assert_allclose(actual[0],actual[-1],rtol=1e-13)

    def test_struve_reduction_against_source_integral(self):
        from scipy.special import jv
        f=np.array([1.,4.,5.,8.]);kb=2000*np.pi*.5*f/6416
        source_struve=np.array([quad(lambda x:4/np.pi*z*x*x*np.sin(z*(1-x*x))*np.sqrt(2-x*x),0,1,epsabs=1e-12)[0] for z in 2*kb])
        expected=kb/2*(jv(1,2*kb)-1j*source_struve)+1j*kb/np.pi
        np.testing.assert_allclose(kirchhoff_amplitude(f,.5,6416),expected,rtol=1e-11,atol=1e-13)

    def test_complex_square_integral_and_refinement(self):
        f=np.array([3.,4.,5.]);y=np.linspace(-50,50,500)
        v=beam(f,y,solid=self.solid)
        actual=integrated_squared_beam(f,y,solid=self.solid)
        np.testing.assert_allclose(actual,np.sum(v*v,axis=0)*(y[1]-y[0]),rtol=1e-14)
        self.assertGreater(np.linalg.norm(actual-np.sum(abs(v)**2,axis=0)*(y[1]-y[0])),.01)
        fine=integrated_squared_beam(f,np.linspace(-50,50,1000),solid=self.solid)
        self.assertLess(np.linalg.norm(fine-actual)/np.linalg.norm(fine),1e-5)

    def test_regularization_and_incompatible_reference_grid(self):
        inp=np.array([0,1,1j],complex);out=np.array([1,2,2j],complex)
        result=wiener(out,inp,.03)
        self.assertEqual(result[0],0)
        np.testing.assert_allclose(result[1:],2/(1+.03**2))
        with self.assertRaises(ValueError):
            system_function(np.ones(1000),.01,np.arange(200)*.2,solid=self.solid)
        with self.assertRaises(ValueError):
            beam([4],[0],solid=self.solid,incidence_deg=30,mode='P')

    def test_bonded_homogeneous_medium_matches_free_gaussian_propagation(self):
        f=np.array([3.,4.,5.]);y=np.array([-2.,0.,2.]);radius=6.35
        actual=bonded_beam(f,y,wedge=self.solid,solid=self.solid,mode='P',
                           radius_mm=radius,z1_mm=8,z2_mm=25)
        zr=np.pi*1000*radius**2*f/self.solid.longitudinal
        denominator=1+1j*B[:,None]*33/zr
        expected=np.sum(A[:,None,None]/denominator[:,None,:]*
            np.exp(-B[:,None,None]*y[None,:,None]**2/(radius**2*denominator[:,None,:])),axis=0)
        np.testing.assert_allclose(actual,expected,rtol=1e-12,atol=1e-14)
        sv=bonded_beam(f,y,wedge=self.solid,solid=self.solid,mode='SV',z1_mm=8,z2_mm=25)
        np.testing.assert_allclose(sv,0,atol=1e-14)

    def test_bonded_shear_branch_between_longitudinal_and_shear_critical_angles(self):
        wedge=Solid(1050,2362.2,1100);steel=Solid(7850,5920,3240)
        alpha=np.degrees(np.arcsin(wedge.longitudinal/steel.shear*np.sin(np.pi/4)))
        actual=bonded_beam([4.],[0.],wedge=wedge,solid=steel,mode='SV',
                           incidence_deg=alpha,z1_mm=8,z2_mm=20)
        self.assertTrue(np.isfinite(actual).all())
        self.assertGreater(abs(actual[0,0]),0)
        with self.assertRaises(ValueError):
            bonded_beam([4.],[0.],wedge=wedge,solid=steel,mode='P',
                        incidence_deg=alpha,z1_mm=8,z2_mm=20)

if __name__=='__main__':unittest.main()
