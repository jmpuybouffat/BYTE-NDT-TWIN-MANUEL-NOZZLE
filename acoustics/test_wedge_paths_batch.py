import unittest
import numpy as np
from acoustics.elastic_interface import Solid
from acoustics.wedge_paths import cylinder_paths,transmitted_green
from acoustics.wedge_paths_batch import cylinder_paths_batch


class BatchRefractionTests(unittest.TestCase):
    def test_same_stationary_paths_and_phase_as_scalar_reference(self):
        steel=Solid(7850,5920,3240);wedge=Solid(1050,2362.2,1100)
        for radius,wall in ((200,20),(80,12)):
            source=np.array([radius+8,1.,-15.])
            targets=np.array([[radius-10,0,0],[radius-8,2,3],[radius-9,-3,-4]])
            for mode in ('P','T'):
                batch=cylinder_paths_batch(steel,source,targets,wedge.longitudinal,mode,radius,wall)
                for target,paths in zip(targets,batch):
                    scalar=cylinder_paths(steel,source,target,wedge.longitudinal,mode,radius,wall)
                    self.assertEqual(len(paths),len(scalar))
                    for actual,expected in zip(paths,scalar):
                        np.testing.assert_allclose(actual['entry_mm'],expected['entry_mm'],rtol=0,atol=1e-7)
                        self.assertAlmostEqual(actual['time_us'],expected['time_us'],places=9)
                        a=transmitted_green(wedge,steel,actual,5e6)['displacement_per_force_m_N']
                        b=transmitted_green(wedge,steel,expected,5e6)['displacement_per_force_m_N']
                        self.assertLess(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-30),1e-7)

    def test_guards(self):
        with self.assertRaises(ValueError):cylinder_paths_batch(Solid(7850,5920,3240),[208,0,0],[[0,0,0]],2362.2)
