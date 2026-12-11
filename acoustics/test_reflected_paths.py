import math
import unittest
import numpy as np
from elastic_interface import Solid
from reflected_paths import stationary_terms, solve_paths, reciprocal_pair

S=Solid(7850,5920,3240)

class TwoPointReflection(unittest.TestCase):
    def test_exact_meridional_image_solution(self):
        p=solve_paths(S,[200,0,-100],[190,0,-90])[0]
        np.testing.assert_allclose(p['reflection_mm'],[180,0,-100+20/3],atol=1e-7)
        self.assertAlmostEqual(p['time_us'],math.hypot(30,10)/3.24,places=10)
        pair=reciprocal_pair(S,p)
        self.assertLess(pair['time_reciprocity_error_us'],1e-10)
        self.assertAlmostEqual(pair['round_trip_time_us'],2*math.hypot(30,10)/3.24,places=10)

    def test_conversion_snell_and_reverse_energy(self):
        for az in (0,1,3):
            a=math.radians(az)
            target=[190*math.cos(a),190*math.sin(a),-90]
            for mi,mo in [('T','P'),('P','T'),('P','P'),('T','T')]:
                paths=solve_paths(S,[200,0,-100],target,mi,mo)
                self.assertTrue(paths)
                for p in paths:
                    self.assertLess(p['snell_residual_us_per_mm'],1e-8)
                    pair=reciprocal_pair(S,p)
                    self.assertLess(pair['time_reciprocity_error_us'],1e-8)
                    self.assertAlmostEqual(p['interface_coefficient']['energy_fraction'],pair['reverse']['interface_coefficient']['energy_fraction'],places=9)

    def test_analytic_gradient_and_hessian(self):
        point=np.array([4.,-95.]);source=np.array([200.,0,-100]);target=np.array([189.,3.,-90]);args=(source,target,180.,3.24,5.92)
        q,t,g,h=stationary_terms(point,*args);epsilon=1e-3
        for i in range(2):
            step=np.eye(2)[i]*epsilon
            plus=stationary_terms(point+step,*args);minus=stationary_terms(point-step,*args)
            self.assertAlmostEqual(g[i],(plus[1]-minus[1])/(2*epsilon),places=7)
            np.testing.assert_allclose(h[:,i],(plus[2]-minus[2])/(2*epsilon),rtol=1e-6,atol=1e-9)

    def test_rotation_and_bore_occlusion(self):
        p=solve_paths(S,[200,0,-100],[190,0,-90],'T','P')[0]
        q=solve_paths(S,[0,200,-100],[0,190,-90],'T','P')[0]
        self.assertAlmostEqual(p['time_us'],q['time_us'],places=10)
        np.testing.assert_allclose(q['reflection_mm'],[-p['reflection_mm'][1],p['reflection_mm'][0],p['reflection_mm'][2]],atol=1e-6)
        self.assertEqual(solve_paths(S,[200,0,0],[-190,0,0]),[])

    def test_invalid(self):
        with self.assertRaises(ValueError):solve_paths(S,[0,0,0],[190,0,0])
        with self.assertRaises(ValueError):solve_paths(S,[200,0,0],[190,0,0],mode_in='X')

if __name__=='__main__':unittest.main()
