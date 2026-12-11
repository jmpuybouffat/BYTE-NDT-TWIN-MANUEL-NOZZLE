import math
import unittest
import numpy as np
from elastic_interface import Solid
from crack_port import prepare,transfer
S=Solid(7850,5920,3240)

class CrackPort(unittest.TestCase):
    def test_normal_far_field_reference(self):
        length=6;width=3;frequency=4e6;distance_mm=1e5;distance=distance_mm*.001
        for pol,speed in [([0,0,1],S.longitudinal),([1,0,0],S.shear)]:
            p=prepare(S,[[0,0,-distance_mm]],[pol],[1],[0,0,0],[0,0,1],[1,0,0],length,width,(16,8))
            value=transfer(p,frequency)['displacement_per_force_m_N']
            k=2*math.pi*frequency/speed
            expected=1j*k*(length*width*1e-6)*np.exp(2j*k*distance)/(8*math.pi**2*S.density*speed**2*distance**2)
            self.assertLess(abs(value-expected)/abs(expected),.001)

    def test_finite_source_convergence_and_normal_invariance(self):
        args=(S,[[199.9,0,-100]],[[2**-.5,0,2**-.5]],[1],[190,0,-90])
        n=[2**-.5,0,-2**-.5];u=[0,1,0]
        a=prepare(*args,n,u,6,3,(12,8));b=prepare(*args,n,u,6,3,(20,12));c=prepare(*args,[-x for x in n],u,6,3,(20,12))
        va=transfer(a,4e6)['displacement_per_force_m_N'];vb=transfer(b,4e6)['displacement_per_force_m_N'];vc=transfer(c,4e6)['displacement_per_force_m_N']
        self.assertLess(abs(va-vb)/abs(vb),.005)
        self.assertLess(abs(vb-vc)/abs(vb),1e-12)

    def test_reflected_terms_and_pair_sum(self):
        p=prepare(S,[[199.9,0,-100]],[[2**-.5,0,2**-.5]],[1],[190,0,-90],[2**-.5,0,-2**-.5],[0,1,0],2,1,(4,4),(200,20),True)
        value=transfer(p,4e6,components=True)
        self.assertIn('R_TP|R_PT',value['components'])
        self.assertLess(abs(sum(value['components'].values())-value['displacement_per_force_m_N']),1e-25)
        self.assertGreater(value['minimum_leg_wavelengths'],3)

if __name__=='__main__':unittest.main()
