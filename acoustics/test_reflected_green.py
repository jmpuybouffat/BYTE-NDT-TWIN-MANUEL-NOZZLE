import unittest
import numpy as np
from acoustics.elastic_interface import Solid
from acoustics.reflected_paths import solve_paths,reciprocal_pair
from acoustics.reflected_green import reflection_dyad,reflected_green,stationary_factor


class ReflectedGreenTests(unittest.TestCase):
    solid=Solid(7850,5920,3240)

    def test_global_green_reciprocity_including_converted_modes(self):
        for mi,mo in (('P','P'),('P','T'),('T','P'),('T','T')):
            path=solve_paths(self.solid,[198,0,-12],[189,3,7],mi,mo)[0]
            reverse=reciprocal_pair(self.solid,path)['reverse']
            a=reflected_green(self.solid,path,4e6)['displacement_per_force_m_N']
            b=reflected_green(self.solid,reverse,4e6)['displacement_per_force_m_N']
            self.assertLess(np.linalg.norm(a-b.T)/np.linalg.norm(a),1e-10)

    def test_normal_incidence_full_transverse_basis_not_only_sv(self):
        # Travelling SV coefficients are -1 at normal incidence, but SV flips
        # its global direction on reflection. SH uses a fixed direction and +1.
        p=reflection_dyad(self.solid,[0,0,1],[0,0,-1],[0,0,1],'P','P',4e6)
        t=reflection_dyad(self.solid,[0,0,1],[0,0,-1],[0,0,1],'T','T',4e6)
        np.testing.assert_allclose(p,np.diag([0,0,1]),atol=1e-14)
        np.testing.assert_allclose(t,np.diag([1,1,0]),atol=1e-14)

    def test_rotation_covariance(self):
        path=solve_paths(self.solid,[198,0,-12],[189,3,7],'T','T')[0]
        a=.37;rotation=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
        rotated=dict(path)
        for key in ('source_mm','target_mm','reflection_mm','normal'):rotated[key]=(rotation@path[key]).tolist()
        rotated['directions']=[(rotation@d).tolist() for d in path['directions']]
        g=reflected_green(self.solid,path,4e6)['displacement_per_force_m_N']
        gr=reflected_green(self.solid,rotated,4e6)['displacement_per_force_m_N']
        np.testing.assert_allclose(gr,rotation@g@rotation.T,rtol=1e-10,atol=1e-24)

    def test_signature_and_caustic_guard(self):
        self.assertAlmostEqual(stationary_factor(np.eye(2))[1].real,1)
        self.assertAlmostEqual(stationary_factor(np.diag([1.,-1.]))[1].imag,-1)
        self.assertAlmostEqual(stationary_factor(np.eye(4))[1].real,1)
        with self.assertRaises(ValueError):stationary_factor(np.diag([1.,1e-12]))
        with self.assertRaises(ValueError):reflection_dyad(self.solid,[0,0,1],[1,0,0],[0,0,1],'P','P',4e6)


if __name__=='__main__':unittest.main()
