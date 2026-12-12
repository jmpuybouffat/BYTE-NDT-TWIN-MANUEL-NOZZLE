import unittest
import numpy as np
from acoustics.elastic_interface import Solid
from acoustics.cavity_kirchhoff_check import kirchhoff_backscatter,compare_backscatter

class CavityKirchhoffCheck(unittest.TestCase):
    solid=Solid(7850,5920,3240)

    def test_longitudinal_high_frequency_limit(self):
        low=compare_backscatter(self.solid,1.5,4e6,'P',512)
        high=compare_backscatter(self.solid,1.5,12e6,'P',512)
        self.assertLess(high['relative_complex_error'],.02)
        self.assertLess(high['relative_complex_error'],low['relative_complex_error'])
        self.assertLess(high['relative_quadrature_change'],1e-3)

    def test_transverse_model_error_is_not_quadrature_error(self):
        value=compare_backscatter(self.solid,1.5,4e6,'SV',1024)
        self.assertGreater(value['relative_complex_error'],.2)
        self.assertLess(value['relative_quadrature_change'],.005)
        self.assertLess(value['exact_modal_boundary_residual'],1e-10)
        self.assertFalse(value['connected_to_operator_calibration'])

    def test_similarity_keeps_ka_and_scales_farfield(self):
        for mode in ('P','SV'):
            a=kirchhoff_backscatter(self.solid,1.5,4e6,mode,256)
            b=kirchhoff_backscatter(self.solid,3.,2e6,mode,256)
            np.testing.assert_allclose(b,np.sqrt(2)*a,rtol=1e-12,atol=1e-14)

if __name__=='__main__':unittest.main()
