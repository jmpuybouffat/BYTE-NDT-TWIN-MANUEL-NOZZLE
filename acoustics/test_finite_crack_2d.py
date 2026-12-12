import json,math
from pathlib import Path
import unittest
import numpy as np
from finite_crack_2d import scattering,convergence_report,core
from elastic_interface import Solid

class FiniteElasticCrack2D(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=json.loads((Path(__file__).parent/'vendor/arim/MATLAB_REFERENCE.json').read_text())
        cls.references={key:np.array(v['real'])+1j*np.array(v['imag']) for key,v in data['arrays'].items()}
        cls.solid=Solid(2700,6300,3100)

    def test_external_matlab_boundary_matrices(self):
        for name,actual in [('A_x_matlab',core.A_x(.5,1e4,5e-5,4)),('A_z_matlab',core.A_z(.5,1e4,5e-5,4))]:
            np.testing.assert_allclose(actual,self.references[name],rtol=1e-5)

    def test_external_matlab_four_mode_response(self):
        inc,out=np.meshgrid(np.linspace(-np.pi,np.pi,3,endpoint=False),np.linspace(-np.pi,np.pi,5,endpoint=False),indexing='xy')
        result=scattering(inc,out,5e6,2.,self.solid)
        for key,value in result.items():
            # Native arim T-incident polarization is opposite to the upstream
            # MATLAB convention, explicitly documented in the source test.
            sign=-1 if key in ('TL','TT') else 1
            np.testing.assert_allclose(sign*value.T,self.references['S_'+key+'_matlab'],rtol=1e-3,atol=1e-9)

    def test_reciprocity_and_normal_conversion_symmetry(self):
        angles=np.array([-.8,-.25,0.,.3,.9]);inc,out=np.meshgrid(angles,angles,indexing='xy')
        r=scattering(inc,out,5e6,2.,self.solid)
        np.testing.assert_allclose(r['LL'],r['LL'].T,rtol=1e-10,atol=1e-12)
        np.testing.assert_allclose(r['TT'],r['TT'].T,rtol=1e-10,atol=1e-12)
        np.testing.assert_allclose(self.solid.shear**2*r['LT'],-self.solid.longitudinal**2*r['TL'].T,rtol=1e-10,atol=1e-7)
        self.assertLess(abs(r['LT'][2,2]),1e-12)
        self.assertGreater(abs(r['LT'][0,3]),.001)

    def test_frequency_length_scaling_and_density(self):
        a=scattering(.3,.7,5e6,2.,self.solid)
        b=scattering(.3,.7,10e6,1.,Solid(7800,6300,3100))
        for key in a:np.testing.assert_allclose(a[key],b[key],rtol=1e-10,atol=1e-12)

    def test_refinement_gate_blocks_unconverged_nozzle_case(self):
        report=convergence_report(np.array([.2,.5,.9]),np.array([.7,.3,1.]),4e6,6.,Solid(7850,5920,3240))
        self.assertFalse(report['numerical_gate_passed'])
        self.assertFalse(report['approved_for_3d_operator_coupling'])

    def test_stable_spherical_bessel_basis(self):
        from scipy.special import spherical_jn
        for x in [.0001,.02,.1,.2,.9,1.]:
            expected=105*spherical_jn(3,x)/x**3
            self.assertAlmostEqual(float(core.basis_function(x)),expected,places=12)
            self.assertLess(abs(core.P(x)-np.exp(2j*x)*expected**2),1e-12)

    def test_invalid_requests(self):
        with self.assertRaises(ValueError):scattering(0,0,-1,2,self.solid)
        with self.assertRaises(ValueError):scattering(float('nan'),0,5e6,2,self.solid)
        with self.assertRaises(ValueError):scattering(0,0,5e6,200,self.solid)

if __name__=='__main__':unittest.main()
