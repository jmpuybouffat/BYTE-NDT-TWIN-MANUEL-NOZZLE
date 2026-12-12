import tempfile
import unittest
import numpy as np
from pathlib import Path
from acoustics.elastic_interface import Solid
from acoustics.crack_operator_cache import get_or_prepare


class OperatorCacheTests(unittest.TestCase):
    def test_nonpersistent_computation_and_low_space(self):
        from unittest.mock import patch
        from collections import namedtuple
        usage=namedtuple('usage','total used free')
        with tempfile.TemporaryDirectory() as directory:
            args=dict(solid=Solid(7850,5920,3240),length_mm=1,width_mm=.75,frequency_hz=4e6,orders=(4,4),tail=30,cache_directory=directory)
            _,hit=get_or_prepare(**args,persist=False);self.assertFalse(hit)
            self.assertEqual(list(Path(directory).glob('*.npz')),[])
            with patch('acoustics.crack_operator_cache.shutil.disk_usage',return_value=usage(100,99,1)):
                _,hit=get_or_prepare(**args);self.assertFalse(hit)
            self.assertEqual(list(Path(directory).glob('*.npz')),[])

    def test_roundtrip_and_changed_geometry(self):
        s=Solid(7850,5920,3240)
        with tempfile.TemporaryDirectory() as directory:
            args=dict(solid=s,length_mm=1,width_mm=.75,frequency_hz=4e6,orders=(4,4),tail=30,cache_directory=directory)
            original,hit=get_or_prepare(**args);self.assertFalse(hit)
            loaded,hit=get_or_prepare(**args);self.assertTrue(hit)
            rng=np.random.default_rng(42);load=rng.normal(size=(3,16))+1j*rng.normal(size=(3,16))
            np.testing.assert_array_equal(original.solve_load(load).coefficients,loaded.solve_load(load).coefficients)
            _,hit=get_or_prepare(**dict(args,length_mm=1.1));self.assertFalse(hit)
            self.assertEqual(len(list(Path(directory).glob('*.npz'))),2)

    def test_incomplete_cache_recomputed(self):
        s=Solid(7850,5920,3240)
        with tempfile.TemporaryDirectory() as directory:
            args=dict(solid=s,length_mm=1,width_mm=.75,frequency_hz=4e6,orders=(4,4),tail=30,cache_directory=directory)
            get_or_prepare(**args)
            path=next(Path(directory).glob('*.npz'));path.write_bytes(b'partial')
            _,hit=get_or_prepare(**args);self.assertFalse(hit)
            _,hit=get_or_prepare(**args);self.assertTrue(hit)
