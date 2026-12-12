import unittest
import numpy as np
from source_aperture import rectangular_aperture

class SourceAperture(unittest.TestCase):
    def test_force_centroid_and_plane(self):
        p,n,w=rectangular_aperture([1,2,-8],[0,0,1],[1,0,0],6,4,5)
        self.assertAlmostEqual(w.sum(),1,places=14)
        np.testing.assert_allclose(w@p,[1,2,-8],atol=1e-13)
        np.testing.assert_allclose(p[:,2],-8)
        np.testing.assert_allclose(w@n,[0,0,1],atol=1e-14)

    def test_rectangular_farfield_matches_analytic_sinc(self):
        # Independent Fraunhofer integral of uniform rectangular force density.
        for order,tol in [(5,2e-6),(9,1e-12)]:
            p,n,w=rectangular_aperture([0,0,0],[0,0,1],[1,0,0],6,4,order)
            q=np.array([.5,.3,0]) # phase gradient radians/mm
            numeric=w@np.exp(1j*(p@q))
            exact=np.sinc(q[0]*3/np.pi)*np.sinc(q[1]*2/np.pi)
            self.assertLess(abs(numeric-exact),tol)

    def test_rotation_covariance_and_point_limit(self):
        a,_,w=rectangular_aperture([0,0,0],[0,0,1],[1,0,0],1e-9,1e-9,5)
        self.assertLess(np.max(np.linalg.norm(a,axis=1)),1e-9)
        rotation=np.array([[0,0,1],[0,1,0],[-1,0,0]])
        p,n,w=rectangular_aperture([1,2,3],[0,0,1],[1,0,0],6,4)
        r,rn,rw=rectangular_aperture(rotation@[1,2,3],rotation@[0,0,1],rotation@[1,0,0],6,4)
        np.testing.assert_allclose(r,p@rotation.T,atol=1e-14)
        np.testing.assert_allclose(rn,n@rotation.T,atol=1e-14)

    def test_wedge_field_coherent_superposition(self):
        from types import SimpleNamespace
        from acoustics.elastic_interface import Solid
        from acoustics.wedge_crack_port import prepare
        steel=Solid(7850,5920,3240);wedge=Solid(1050,2362.2,1100)
        normal=np.array([.5,0,np.sqrt(.75)])
        points,pols,weights=rectangular_aperture([-14,0,-8],normal,[0,1,0],2,2,3)
        args=dict(steel=steel,wedge=wedge,length_mm=1,width_mm=.75,
                  center_mm=[0,0,10],normal=[0,0,1],length_axis=[1,0,0],counts=(4,4))
        crack=SimpleNamespace(solid=steel,length_mm=1,width_mm=.75,frequency_hz=4e6,orders=(4,4))
        aperture=prepare(**args,sources_mm=points,polarizations=pols,weights=weights)
        actual=aperture.loads(crack)
        expected=sum(weight*prepare(**args,sources_mm=[point],polarizations=[pol],weights=[1.]).loads(crack)
                     for point,pol,weight in zip(points,pols,weights))
        self.assertLess(np.linalg.norm(actual-expected)/np.linalg.norm(expected),1e-12)

if __name__=='__main__':unittest.main()
