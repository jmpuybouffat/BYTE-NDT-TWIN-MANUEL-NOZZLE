import math
import unittest
from elastic_interface import Solid
from cylindrical_paths import trace
S = Solid(7850, 5920, 3240)

class Paths(unittest.TestCase):
    def test_normal_time(self):
        result = trace(S, 200, 20, -100, 0, max_reflections=1)
        self.assertEqual(len(result['segments']), 2)
        self.assertAlmostEqual(result['segments'][0]['end_time_us'], 20/3.24)
        self.assertAlmostEqual(result['segments'][1]['end_time_us'], 40/3.24)
        self.assertEqual(result['segments'][1]['end_mm'], (200,-100))

    def test_snell_and_energy(self):
        for mode in ('P', 'SV', 'SH'):
            for angle in (0,20,35,45,65):
                result = trace(S, 200, 20, -100, angle, mode, 3)
                self.assertAlmostEqual(result['terminal_energy']+result['discarded_energy'], 1, places=10)
                for seg in result['segments']:
                    r,z = seg['end_mm']
                    self.assertIn(r,(180,200))
                    self.assertGreater(seg['end_time_us'],seg['start_time_us'])
                    a,b=seg['start_mm'],seg['end_mm']
                    slowness=(b[1]-a[1])/seg['length_mm']/S.speed(seg['mode'])
                    self.assertAlmostEqual(slowness,math.sin(math.radians(angle))/S.speed(mode),places=12)

    def test_conversion(self):
        modes={s['mode'] for s in trace(S,200,20,-100,20,'SV',1)['segments']}
        self.assertEqual(modes,{'P','SV'})
        modes={s['mode'] for s in trace(S,200,20,-100,45,'SV',1)['segments']}
        self.assertEqual(modes,{'SV'})

    def test_invalid(self):
        with self.assertRaises(ValueError):trace(S,200,201,-100,45)
        with self.assertRaises(ValueError):trace(S,200,20,-100,45,max_reflections=-1)

if __name__=='__main__':unittest.main()
