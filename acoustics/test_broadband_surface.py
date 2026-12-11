import unittest
import numpy as np
from broadband_surface import response

class Broadband(unittest.TestCase):
    def test_time_and_real_signal(self):
        r=response()
        self.assertLess(abs(r['peak_time_us']-r['center_time_us']),.4)
        self.assertGreater(max(r['rf']),0)
        self.assertLess(min(r['rf']),0)
        self.assertTrue(np.isfinite(r['rf']).all())

    def test_quadrature_convergence(self):
        a=response(aperture_count=16,surface_count=24)
        b=response(aperture_count=22,surface_count=32)
        relative=np.linalg.norm(np.array(a['rf'])-b['rf'])/np.linalg.norm(b['rf'])
        self.assertLess(relative,.04)

    def test_window_rejected(self):
        with self.assertRaises(ValueError):response(depth_mm=100,lateral_mm=100)

if __name__=='__main__':unittest.main()
