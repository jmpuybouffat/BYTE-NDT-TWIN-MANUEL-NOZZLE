import unittest
import numpy as np
from acoustics.elastic_interface import Solid
from acoustics.wedge_reflected_paths import stationary_terms,solve_paths,transmitted_reflected_green
from acoustics.wedge_reflected_paths_batch import _terms,solve_paths_batch


class BatchReflectedTests(unittest.TestCase):
    steel=Solid(7850,5920,3240)
    wedge=Solid(1050,2362.2,1100)

    def test_derivatives_and_four_mode_fields_match_scalar_reference(self):
        for radius,wall in ((200.,20.),(80.,12.)):
            source=np.array([radius+8,0.,-12.]);targets=np.array([[radius-10,2.,0.],[radius-8,-2.,3.],[radius-9,1.,-1.]])
            for mi,mo in (('P','P'),('P','T'),('T','P'),('T','T')):
                batch=solve_paths_batch(self.steel,self.wedge,source,targets,mi,mo,outer_radius_mm=radius,thickness_mm=wall)
                for target,paths in zip(targets,batch):
                    scalar=solve_paths(self.steel,self.wedge,source,target,mi,mo,outer_radius_mm=radius,thickness_mm=wall)
                    self.assertEqual(len(paths),len(scalar))
                    for a,b in zip(paths,scalar):
                        self.assertAlmostEqual(a['time_us'],b['time_us'],places=9)
                        np.testing.assert_allclose(a['entry_mm'],b['entry_mm'],atol=1e-8,rtol=0)
                        np.testing.assert_allclose(a['reflection_mm'],b['reflection_mm'],atol=1e-8,rtol=0)
                        ga=transmitted_reflected_green(self.wedge,self.steel,a,4e6)['displacement_per_force_m_N']
                        gb=transmitted_reflected_green(self.wedge,self.steel,b,4e6)['displacement_per_force_m_N']
                        self.assertLess(np.linalg.norm(ga-gb)/max(np.linalg.norm(gb),1e-30),1e-9)
            speeds=np.array([2.3622,3.24,5.92]);p=np.array([[1.,-8.,2.,-3.],[3.,-4.,1.,-1.],[2.,-6.,0.,-2.]])
            result=_terms(p,source,targets,speeds,radius,radius-wall)
            for i,target in enumerate(targets):
                reference=stationary_terms(p[i],source,target,speeds,'cylinder',radius,wall)
                for a,b in zip(result,reference):np.testing.assert_allclose(a[i],b,rtol=1e-12,atol=1e-13)

    def test_input_guards(self):
        with self.assertRaises(ValueError):solve_paths_batch(self.steel,self.wedge,[208,0,0],[])
        with self.assertRaises(ValueError):solve_paths_batch(self.steel,self.wedge,[208,0,0],[[0,0,0]])


if __name__=='__main__':unittest.main()
