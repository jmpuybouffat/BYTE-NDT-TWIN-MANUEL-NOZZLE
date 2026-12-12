import unittest
from scattering_domains import assess

class Domains(unittest.TestCase):
    def test_opaque_crack_excludes_born_even_when_small(self):
        for length in (.01,6.,100.):
            d=assess(4,5920,3240,length,3)
            self.assertFalse(d['born']['physical_family_compatible'])
            self.assertTrue(d['kirchhoff']['physical_family_compatible'])
            self.assertTrue(d['gtd']['physical_family_compatible'])
            self.assertFalse(d['kirchhoff']['size_alone_establishes_validity'])
        self.assertAlmostEqual(d['waves']['T']['wavelength_mm'],.81)
        self.assertAlmostEqual(d['waves']['L']['wavelength_mm'],1.48)

    def test_born_requires_both_smallness_and_weak_contrast(self):
        def domain(radius,contrast):return assess(4,5920,3240,.04,.04,hypothesis='WEAK_DENSITY_INCLUSION',radius_mm=radius,density_contrast=contrast)
        self.assertTrue(domain(.02,.01)['point_born_domain_accepted'])
        self.assertFalse(domain(.02,.2)['point_born_domain_accepted'])
        self.assertFalse(domain(.2,.01)['point_born_domain_accepted'])

    def test_invalid(self):
        with self.assertRaises(ValueError):assess(0,5920,3240,6,3)
        with self.assertRaises(ValueError):assess(4,5920,3240,6,3,hypothesis='AUTOMATIC_SIZE_ONLY')

if __name__=='__main__':unittest.main()
