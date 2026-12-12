import unittest
import numpy as np
from acoustics.elastic_interface import Solid
from acoustics.elastic_green import direct_green
from acoustics.green_traction import direct_gradient,direct_traction


class GreenTractionTests(unittest.TestCase):
    solid=Solid(7850,5920,3240)

    def test_gradient_against_independent_green_finite_differences(self):
        s=self.solid;source=np.array([1.,-2.,.5]);target=np.array([12.,3.,7.]);step=1e-5
        for f in (0,1.,1e3,4e6,5e6):
            numerical=np.empty((3,3,3),complex)
            for axis in range(3):
                delta=np.eye(3)[axis]*step
                numerical[:,:,axis]=(direct_green(s,source,target+delta,f)-direct_green(s,source,target-delta,f))/(2*step*.001)
            actual=direct_gradient(s,source,np.array([target]),f)[0]
            self.assertLess(np.linalg.norm(actual-numerical)/np.linalg.norm(numerical),2e-8)

    def test_static_limit_symmetry_and_traction(self):
        s=self.solid;points=np.array([[3.,2.,4.],[-3.,-2.,-4.]])
        g=direct_gradient(s,[0,0,0],points,0)
        np.testing.assert_allclose(g[0],-g[1])
        np.testing.assert_allclose(g,g.transpose(0,2,1,3))
        np.testing.assert_allclose(direct_gradient(s,[0,0,0],points,1),g,rtol=1e-9,atol=1e-22)
        plus=direct_traction(s,[0,0,0],points,[.2,.3,.4],[0,0,1],4e6)
        minus=direct_traction(s,[0,0,0],points,[.2,.3,.4],[0,0,-1],4e6)
        np.testing.assert_allclose(plus,-minus)

    def test_guards(self):
        with self.assertRaises(ValueError):direct_gradient(self.solid,[0,0,0],[[0,0,0]],4e6)
        with self.assertRaises(ValueError):direct_gradient(self.solid,[0,0,0],[[1,0,0]],-1)
