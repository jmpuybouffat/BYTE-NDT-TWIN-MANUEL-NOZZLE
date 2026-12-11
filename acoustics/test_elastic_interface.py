import math
import unittest
from elastic_interface import Solid, solve

STEEL = Solid(7850, 5920, 3240)
ALUMINIUM = Solid(2700, 6320, 3130)

class Interfaces(unittest.TestCase):
    def test_identical_media(self):
        for mode in ('P', 'SV', 'SH'):
            for angle in (0, 20, 45, 70, 85):
                r = solve(STEEL, mode, angle, STEEL)
                self.assertAlmostEqual(r['channels']['T_'+mode]['real'], 1, places=11)
                for name, value in r['channels'].items():
                    if name != 'T_'+mode:
                        self.assertLess(value['magnitude'], 1e-11)

    def test_normal_impedance(self):
        for mode in ('P', 'SV', 'SH'):
            z1 = STEEL.density*STEEL.speed(mode)
            z2 = ALUMINIUM.density*ALUMINIUM.speed(mode)
            r = solve(STEEL, mode, 0, ALUMINIUM)['channels']
            expected = (z2-z1)/(z1+z2)*( -1 if mode == 'SH' else 1)
            self.assertAlmostEqual(r['R_'+mode]['real'], expected, places=12)
            self.assertAlmostEqual(r['T_'+mode]['real'], 2*z1/(z1+z2), places=12)

    def test_free_normal(self):
        for mode in ('P', 'SV', 'SH'):
            r = solve(STEEL, mode, 0)['channels']['R_'+mode]
            self.assertAlmostEqual(r['real'], 1 if mode == 'SH' else -1, places=12)

    def test_energy_and_boundary(self):
        critical = math.degrees(math.asin(STEEL.shear/STEEL.longitudinal))
        for medium in (None, STEEL, ALUMINIUM):
            for mode in ('P', 'SV', 'SH'):
                for angle in (0, 10, 20, 30, critical-1e-5, critical+1e-5, 45, 60, 80, 89):
                    with self.subTest(mode=mode, angle=angle, medium=medium):
                        r = solve(STEEL, mode, angle, medium)
                        self.assertAlmostEqual(r['energy_sum'], 1, places=10)
                        self.assertLess(r['boundary_residual'], 1e-12)

    def test_supercritical_conversion(self):
        r = solve(STEEL, 'SV', 40)['channels']
        self.assertTrue(r['R_P']['evanescent'])
        self.assertEqual(r['R_P']['energy_fraction'], 0)
        self.assertAlmostEqual(r['R_SV']['magnitude'], 1, places=12)
        self.assertGreater(abs(r['R_SV']['imag']), .01)
        self.assertGreater(solve(STEEL, 'SV', 20)['channels']['R_P']['energy_fraction'], .01)

    def test_reciprocity_and_frequency(self):
        for mode1 in ('P', 'SV'):
            for mode2 in ('P', 'SV'):
                p = math.sin(math.radians(20))/STEEL.speed(mode1)
                a2 = math.degrees(math.asin(p*ALUMINIUM.speed(mode2)))
                forward = solve(STEEL, mode1, 20, ALUMINIUM)
                reverse = solve(ALUMINIUM, mode2, a2, STEEL)
                self.assertAlmostEqual(forward['channels']['T_'+mode2]['energy_fraction'],
                    reverse['channels']['T_'+mode1]['energy_fraction'], places=11)
                low = solve(STEEL, mode1, 20, ALUMINIUM, 1e6)
                for key in forward['channels']:
                    self.assertAlmostEqual(forward['channels'][key]['real'], low['channels'][key]['real'], places=11)

    def test_invalid(self):
        for args in ((0, 5920, 3240), (7850, 1000, 3240)):
            with self.assertRaises(ValueError): Solid(*args)
        for angle in (-1, 90, float('nan')):
            with self.assertRaises(ValueError): solve(STEEL, 'P', angle)

if __name__ == '__main__': unittest.main()
