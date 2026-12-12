import unittest
import numpy as np
from scipy.special import roots_legendre
from acoustics.elastic_interface import Solid
from acoustics.finite_crack_3d import prepare,Solution


def sphere(nz=40,nphi=80):
    z,w=roots_legendre(nz);phi=np.arange(nphi)*2*np.pi/nphi
    shape=(nz,nphi)
    d=np.stack((np.sqrt(1-z[:,None]**2)*np.cos(phi),np.sqrt(1-z[:,None]**2)*np.sin(phi),np.broadcast_to(z[:,None],shape)),axis=-1).reshape(-1,3)
    return d,np.broadcast_to(w[:,None]*2*np.pi/nphi,shape).ravel()


class FiniteCrack3DTests(unittest.TestCase):
    solid=Solid(7850,5920,3240)

    @classmethod
    def setUpClass(cls):cls.crack=prepare(cls.solid,2,1.5,1e6,(4,4),tail=40)

    def test_independent_radiation_energy_all_polarizations(self):
        c=self.crack;rng=np.random.default_rng(42)
        coefficients=(rng.normal(size=(3,16))+1j*rng.normal(size=(3,16)))*1e-8
        result=Solution(c,coefficients);d,w=sphere()
        far=result.radiated_power(d,w)
        surface=.5*2*np.pi*c.frequency_hz*np.vdot(coefficients.ravel(),c.matrix@coefficients.ravel()).imag
        self.assertGreater(surface,0)
        self.assertLess(abs(far/surface-1),2e-8)

    def test_reciprocal_compliance_and_free_face_weak_equation(self):
        c=self.crack
        np.testing.assert_allclose(c.matrix,c.matrix.T,rtol=1e-12,atol=1e-5)
        rng=np.random.default_rng(15);a=rng.normal(size=(3,16))+1j*rng.normal(size=(3,16));b=rng.normal(size=(3,16))+1j*rng.normal(size=(3,16))
        wa=c.solve_load(a).coefficients;wb=c.solve_load(b).coefficients
        self.assertLess(abs(np.sum(a*wb)-np.sum(b*wa))/abs(np.sum(a*wb)),1e-12)
        np.testing.assert_allclose((c.matrix@wa.ravel()).reshape(3,16),a,rtol=1e-11,atol=1e-11)

    def test_finite_support_and_wave_polarization(self):
        c=self.crack;r=c.solve_plane_wave([0,0,-1],[0,0,-1],'L')
        opening=r.opening([[0,0],[1,0],[1.1,0],[0,.8]])
        self.assertGreater(abs(opening[0,2]),0)
        np.testing.assert_array_equal(opening[1:],0)
        d,w=sphere(12,24);fields=r.far_field(d)
        np.testing.assert_allclose(np.cross(d,fields['L']),0,atol=1e-15)
        np.testing.assert_allclose(np.sum(d*fields['T'],axis=1),0,atol=1e-15)

    def test_order_and_tail_convergence_declared_case(self):
        # 6 x 3 mm at 1 MHz: this does not certify the 4-5 MHz application.
        responses=[]
        d=np.array([.2,.1,-np.sqrt(.95)])
        for orders,tail in (((6,6),40),((8,8),40),((10,10),40),((10,10),70)):
            c=prepare(self.solid,6,3,1e6,orders,tail=tail)
            waves=c.solve_plane_wave(d,d,'L').far_field(np.array([-d]))
            responses.append(np.concatenate([waves[m].ravel() for m in ('L','T')]))
        error=lambda a,b:np.linalg.norm(a-b)/np.linalg.norm(b)
        self.assertLess(error(responses[1],responses[2]),.003)
        self.assertLess(error(responses[2],responses[3]),.001)
        self.assertLess(error(responses[1],responses[2]),error(responses[0],responses[1]))

    def test_pointwise_free_face_traction_declared_case(self):
        c=prepare(self.solid,6,3,1e6,(12,12),tail=60)
        d=np.array([.2,.1,-np.sqrt(.95)])
        r=c.solve_plane_wave(d,d,'L')
        points=[[0,0],[.5,.4],[-1,-.5],[1.5,0]]
        residual=r.face_residual(points)
        self.assertLess(residual['relative_max'],.002)
        pol=np.cross(d,[0,1,0]);pol/=np.linalg.norm(pol)
        self.assertLess(c.solve_plane_wave(d,pol,'T').face_residual(points)['relative_max'],.002)
        with self.assertRaises(ValueError):r.face_residual([[3,0]])

    def test_quadrature_refinement_and_compact_factors(self):
        d=np.array([.2,.1,-np.sqrt(.95)]);responses=[]
        for scale in (1,1.5):
            c=prepare(self.solid,6,3,1e6,(8,8),tail=40,quadrature_scale=scale,retain_matrix=False)
            self.assertIsNone(c.matrix)
            waves=c.solve_plane_wave(d,d,'L').far_field(-d[None,:])
            responses.append(np.r_[waves['L'].ravel(),waves['T'].ravel()])
        self.assertLess(np.linalg.norm(responses[0]-responses[1])/np.linalg.norm(responses[1]),1e-8)

    def test_guards(self):
        for controls in ({'frequency_hz':0},{'length_mm':-1},{'orders':(1,4)},{'tail':5}):
            args=dict(solid=self.solid,length_mm=2,width_mm=1.5,frequency_hz=1e6,orders=(4,4));args.update(controls)
            with self.assertRaises(ValueError):prepare(**args)
        with self.assertRaises(ValueError):self.crack.solve_plane_wave([0,0,1],[1,0,0],'L')
        with self.assertRaises(ValueError):self.crack.solve_load(np.zeros((2,16)))
