import unittest
import numpy as np
from elastic_interface import Solid
from cavity_cylinder import modal_solution, far_field, cylindrical_s_matrix, displacement
S=Solid(7850,5920,3240)

class CavityCylinder(unittest.TestCase):
    def test_boundary_and_convergence(self):
        for mode in ('P','SV'):
            a=modal_solution(S,1.5,4e6,mode)
            b=modal_solution(S,1.5,4e6,mode,terms=a['terms']+10)
            self.assertLess(max(v['boundary_residual'] for v in a['modes']),1e-10)
            aa=far_field(a,np.linspace(0,360,181));bb=far_field(b,np.linspace(0,360,181))
            for k in ('P','SV'):np.testing.assert_allclose(aa[k],bb[k],rtol=1e-9,atol=1e-10)

    def test_cylindrical_energy_flux_unitarity(self):
        # Equal potential amplitudes have equal integrated cylindrical energy flux.
        for frequency in (.1e6,1e6,4e6):
            for n in range(10):
                scattering=cylindrical_s_matrix(S,1.5,frequency,n)
                np.testing.assert_allclose(scattering.conj().T@scattering,np.eye(2),rtol=1e-8,atol=1e-8)

    def test_converted_backscatter_symmetry(self):
        for mode in ('P','SV'):
            value=far_field(modal_solution(S,1.5,4e6,mode),[0,30,90,180])
            converted=value['SV' if mode=='P' else 'P']
            self.assertLess(abs(converted[0]),1e-10)
            self.assertLess(abs(converted[-1]),1e-10)
            self.assertGreater(max(abs(converted[1:-1])),.01)

    def test_cartesian_free_traction(self):
        # Independent Cartesian finite differences of the total displacement.
        for mode in ('P','SV'):
            sol=modal_solution(S,1.5,4e6,mode);h=1e-5
            for angle in (0,25,70,130,180):
                theta=np.radians(angle);n=np.array([np.cos(theta),np.sin(theta)]);point=1.5*n
                derivatives=[]
                for axis in np.eye(2):
                    values=displacement(sol,np.array([point+h*axis,point-h*axis]))
                    derivatives.append((values[0]-values[1])/(2*h))
                gradient=np.array(derivatives).T
                lam_over_mu=S.longitudinal**2/S.shear**2-2
                stress=lam_over_mu*np.trace(gradient)*np.eye(2)+gradient+gradient.T
                self.assertLess(np.linalg.norm(stress@n)/sol['ks_per_mm'],1e-6)

    def test_scale_invariance(self):
        # Keep k*a fixed: displacement far-field amplitude scales as sqrt(length).
        for mode in ('P','SV'):
            a=far_field(modal_solution(S,1.5,4e6,mode),[20,70,180])
            b=far_field(modal_solution(S,3.,2e6,mode),[20,70,180])
            for k in ('P','SV'):np.testing.assert_allclose(b[k],np.sqrt(2)*a[k],rtol=1e-10,atol=1e-10)

if __name__=='__main__':unittest.main()
