import math
import unittest
import numpy as np
from elastic_interface import Solid
from spectral_crack_2d import prepare,solve_plane_wave,scattering,traction_symbols,basis_transform

S=Solid(7850,5920,3240)

class SpectralCrack(unittest.TestCase):
    def test_plane_and_static_traction_limits(self):
        x,z=traction_symbols(np.array([0.,1e4]),S)
        xi=S.shear/S.longitudinal
        self.assertAlmostEqual(abs(x[0]+.25j),0,places=14)
        self.assertAlmostEqual(abs(z[0]+.25j/xi),0,places=14)
        reference=.5*(1-xi*xi)*1e4
        self.assertLess(abs(x[1]/reference-1),1e-7)
        self.assertLess(abs(z[1]/reference-1),1e-7)

    def test_fourier_basis_against_real_space_quadrature(self):
        from scipy.special import roots_legendre,eval_chebyu
        nodes,weights=roots_legendre(600);a=.003;q=np.array([-6000.,-1800.,0.,3100.,7600.])
        basis=np.array([eval_chebyu(n,nodes)*np.sqrt(1-nodes*nodes) for n in range(12)])
        expected=a*(basis*weights)@np.exp(-1j*np.outer(a*nodes,q))
        actual=basis_transform(12,q,a)
        np.testing.assert_allclose(actual,expected,rtol=1e-5,atol=2e-9)

    def test_basis_and_spectral_cutoff_convergence(self):
        inc=np.array([.2,.5,.9]);out=np.array([.7,.3,1.]);vectors=[]
        for order in (28,36,44):
            r=scattering(inc,out,4e6,6.,S,order)
            vectors.append(np.concatenate([r[k] for k in ('LL','LT','TL','TT')]))
        errors=[np.linalg.norm(b-a)/np.linalg.norm(b) for a,b in zip(vectors,vectors[1:])]
        self.assertLess(errors[-1],1e-6)
        self.assertLess(errors[-1],errors[0]*.001)
        high=scattering(inc,out,4e6,6.,S,44,120)
        last=np.concatenate([high[k] for k in ('LL','LT','TL','TT')])
        self.assertLess(np.linalg.norm(last-vectors[-1])/np.linalg.norm(last),1e-6)

    def test_traction_free_faces_and_zero_opening_outside(self):
        crack=prepare(S,6.,4e6,44)
        for mode in ('L','T'):
            solution=solve_plane_wave(crack,mode,.3)
            report=solution.face_residual(np.linspace(-2.94,2.94,151))
            self.assertLess(report['relative_max'],1e-5)
            np.testing.assert_array_equal(solution.opening([-4.,-3.,3.,4.]),np.zeros((2,4)))

    def test_elastic_optical_theorem_energy_balance(self):
        angles=np.linspace(-np.pi,np.pi,720,endpoint=False)
        crack=prepare(S,6.,4e6,44)
        for beta in (0.,.3,.9):
            for mi,ci,overlap in [('L',S.longitudinal,1),('T',S.shear,-1)]:
                solution=solve_plane_wave(crack,mi,beta)
                radiated=solution.scattering(angles);forward=solution.scattering([beta-np.pi])
                power=sum((co/ci)**2*2*np.pi*np.mean(abs(radiated[mo])**2) for mo,co in [('L',S.longitudinal),('T',S.shear)])
                extinction=-2*np.real(np.exp(1j*np.pi/4)*forward[mi][0]*overlap)
                self.assertGreater(power,0)
                self.assertLess(abs(power-extinction)/power,1e-8)

    def test_reciprocity_scale_and_band(self):
        angles=np.array([-.8,-.25,0.,.3,.9]);i,o=np.meshgrid(angles,angles,indexing='xy')
        r=scattering(i,o,4e6,6.,S,44)
        np.testing.assert_allclose(r['LL'],r['LL'].T,rtol=1e-10,atol=1e-12)
        np.testing.assert_allclose(r['TT'],r['TT'].T,rtol=1e-10,atol=1e-12)
        np.testing.assert_allclose(S.shear**2*r['LT'],-S.longitudinal**2*r['TL'].T,rtol=1e-10,atol=1e-7)
        for f in (2e6,4e6,6e6):
            base=scattering(np.array([.2,.5,.9]),np.array([.7,.3,1.]),f,6.,S)
            refined=scattering(np.array([.2,.5,.9]),np.array([.7,.3,1.]),f,6.,S,prepare(S,6.,f).order+8)
            a=np.concatenate(list(base.values()));b=np.concatenate(list(refined.values()))
            self.assertLess(np.linalg.norm(a-b)/np.linalg.norm(b),1e-5)
        second=scattering(i,o,8e6,3.,Solid(2700,5920,3240),44)
        for key in r:np.testing.assert_allclose(r[key],second[key],rtol=1e-11,atol=1e-12)

    def test_input_guards(self):
        with self.assertRaises(ValueError):prepare(S,-1,4e6)
        with self.assertRaises(ValueError):prepare(S,6,4e6,order=2)
        with self.assertRaises(ValueError):scattering(float('nan'),0,4e6,6,S)
        with self.assertRaises(ValueError):solve_plane_wave(prepare(S,6,4e6),'SH',0)

if __name__=='__main__':unittest.main()
