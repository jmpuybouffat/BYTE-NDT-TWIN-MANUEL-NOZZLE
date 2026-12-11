import math
import unittest
import numpy as np
from elastic_interface import Solid
from elastic_crack import local_opening, traction_per_omega, rectangular_fourier, plane_wave_amplitude, rectangle_nodes
S=Solid(7850,5920,3240)

class ElasticCrack(unittest.TestCase):
    def test_normal_pulse_echo_reference(self):
        area=6*3
        for mode,pol,speed in [('P',[0,0,1],S.longitudinal),('T',[1,0,0],S.shear),('T',[0,1,0],S.shear)]:
            value=plane_wave_amplitude(S,4e6,mode,[0,0,1],pol,mode,[0,0,-1],pol,[0,0,1],[1,0,0],6,3)
            k=2*math.pi*4e6/(1000*speed)
            self.assertAlmostEqual(abs(value-1j*k*area/(2*math.pi)),0,places=11)

    def test_reciprocal_bistatic_pair(self):
        di=np.array([.3,0,math.sqrt(.91)]);do=np.array([.5,0,-math.sqrt(.75)])
        for mi,ei in [('P',di),('T',[0,1,0]),('T',[math.sqrt(.91),0,-.3])]:
            for mo,er in [('P',do),('T',[0,1,0]),('T',[math.sqrt(.75),0,.5])]:
                forward=plane_wave_amplitude(S,4e6,mi,di,ei,mo,do,er,[0,0,1],[1,0,0],6,3)
                reverse=plane_wave_amplitude(S,4e6,mo,-do,er,mi,-di,ei,[0,0,1],[1,0,0],6,3)
                ci=S.longitudinal if mi=='P' else S.shear;co=S.longitudinal if mo=='P' else S.shear
                np.testing.assert_allclose(forward*co**2,reverse*ci**2,rtol=1e-10,atol=1e-7)

    def test_normal_flip_and_complex_surface_field(self):
        theta=math.radians(40);d=[math.sin(theta),0,math.cos(theta)];e=[math.cos(theta),0,-math.sin(theta)]
        a=local_opening(S,'T',d,e,[0,0,1]);b=local_opening(S,'T',d,e,[0,0,-1])
        np.testing.assert_allclose(a,-b,atol=1e-12)
        self.assertGreater(np.linalg.norm(a.imag),.01)  # evanescent P affects the opening
        value=plane_wave_amplitude(S,4e6,'T',d,e,'T',[-x for x in d],e,[0,0,1],[1,0,0],6,3)
        flipped=plane_wave_amplitude(S,4e6,'T',d,e,'T',[-x for x in d],e,[0,0,-1],[1,0,0],6,3)
        self.assertAlmostEqual(abs(value-flipped),0,places=12)

    def test_surface_integral_and_diffraction_zero(self):
        points,weights=rectangle_nodes([0,0,0],[0,0,1],[1,0,0],6,3,(32,24))
        q=np.array([1700.,300.,2000.])
        integrated=np.sum(weights*np.exp(1j*(points*.001)@q))
        reference=rectangular_fourier([0,0,1],[1,0,0],6,3,q)
        self.assertAlmostEqual(abs(integrated-reference),0,places=15)
        self.assertLess(abs(rectangular_fourier([0,0,1],[1,0,0],6,3,[2*math.pi/.006,0,0])),1e-18)

if __name__=='__main__':unittest.main()
