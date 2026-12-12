import math
import unittest
import numpy as np
from elastic_interface import Solid
from crack_port import prepare,transfer,spectrum
S=Solid(7850,5920,3240)

class CrackPort(unittest.TestCase):
    def test_normal_far_field_reference(self):
        length=6;width=3;frequency=4e6;distance_mm=1e5;distance=distance_mm*.001
        for pol,speed in [([0,0,1],S.longitudinal),([1,0,0],S.shear)]:
            p=prepare(S,[[0,0,-distance_mm]],[pol],[1],[0,0,0],[0,0,1],[1,0,0],length,width,(16,8))
            value=transfer(p,frequency)['displacement_per_force_m_N']
            k=2*math.pi*frequency/speed
            expected=-1j*k*(length*width*1e-6)*np.exp(2j*k*distance)/(8*math.pi**2*S.density*speed**2*distance**2)
            self.assertLess(abs(value-expected)/abs(expected),.001)

    def test_free_plane_image_phase_with_gaussian_taper(self):
        # Independent physical sign check: stationary-phase limit of the
        # traction-free half-space image Green response, fixed Tx/Rx force axis.
        # The taper gives an analytic Fresnel integral with negligible edges.
        distance_mm=1e5;width_mm=600.;f=1e6
        port=prepare(S,[[0,0,-distance_mm]],[[1,0,0]],[1],[0,0,0],[0,0,1],[1,0,0],6000,6000,(80,80))
        for node in port['nodes']:
            rho2=float(np.sum(node['point_mm'][:2]**2))
            node['area_m2']*=math.exp(-rho2/(width_mm*width_mm))
        actual=transfer(port,f)['displacement_per_force_m_N']
        r=distance_mm*.001;w=width_mm*.001;k=2*math.pi*f/S.shear;mu=S.density*S.shear**2
        image=np.exp(2j*k*r)/(8*math.pi*mu*r)
        expected=image/(1+1j*r/(k*w*w))
        self.assertLess(abs(actual-expected)/abs(expected),.01)
        self.assertGreater((actual/expected).real,.99)

    def test_finite_source_convergence_and_normal_invariance(self):
        args=(S,[[199.9,0,-100]],[[2**-.5,0,2**-.5]],[1],[190,0,-90])
        n=[2**-.5,0,-2**-.5];u=[0,1,0]
        a=prepare(*args,n,u,6,3,(12,8));b=prepare(*args,n,u,6,3,(20,12));c=prepare(*args,[-x for x in n],u,6,3,(20,12))
        va=transfer(a,4e6)['displacement_per_force_m_N'];vb=transfer(b,4e6)['displacement_per_force_m_N'];vc=transfer(c,4e6)['displacement_per_force_m_N']
        self.assertLess(abs(va-vb)/abs(vb),.005)
        self.assertLess(abs(vb-vc)/abs(vb),1e-12)

    def test_batched_frequency_integral_preserves_complex_phase(self):
        p=prepare(S,[[199.9,0,-100],[199.8,0,-99.8]],[[2**-.5,0,2**-.5],[0,1,0]],[.6,.4],
                  [190,0,-90],[2**-.5,0,-2**-.5],[0,1,0],2,1,(12,8),(200,20),False)
        frequencies=np.linspace(2e6,6e6,73)
        expected=np.array([transfer(p,float(f))['displacement_per_force_m_N'] for f in frequencies])
        actual=spectrum(p,frequencies)
        np.testing.assert_allclose(actual,expected,rtol=2e-12,atol=1e-24)

    def test_reflected_terms_and_pair_sum(self):
        p=prepare(S,[[199.9,0,-100]],[[2**-.5,0,2**-.5]],[1],[190,0,-90],[2**-.5,0,-2**-.5],[0,1,0],2,1,(4,4),(200,20),True)
        value=transfer(p,4e6,components=True)
        self.assertIn('R_TP|R_PT',value['components'])
        self.assertLess(abs(sum(value['components'].values())-value['displacement_per_force_m_N']),1e-25)
        self.assertGreater(value['minimum_leg_wavelengths'],3)
        np.testing.assert_allclose(spectrum(p,[3e6,4e6,5e6]),[transfer(p,f)['displacement_per_force_m_N'] for f in [3e6,4e6,5e6]],rtol=2e-12,atol=1e-24)

if __name__=='__main__':unittest.main()
