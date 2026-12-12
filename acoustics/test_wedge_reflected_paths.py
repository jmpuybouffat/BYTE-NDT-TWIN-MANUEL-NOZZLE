import unittest
import numpy as np
from acoustics.elastic_interface import Solid,solve
from acoustics.wedge_paths import planar_path,transmitted_green
from acoustics.reflected_green import reflection_dyad
from acoustics.wedge_reflected_paths import stationary_terms,solve_paths,transmitted_reflected_green,reverse_reflected_transmitted_green


class WedgeReflectedTests(unittest.TestCase):
    steel=Solid(7850,5920,3240)
    wedge=Solid(1050,2362.2,1100)

    def test_four_coordinate_analytic_gradient_and_hessian(self):
        for geometry,source,target,parameters in [('plane',np.array([-12.,1.,-8.]),np.array([7.,3.,10.]),np.array([-8.,2.,1.,4.])),('cylinder',np.array([208.,0.,-12.]),np.array([190.,2.,0.]),np.array([1.,-8.,2.,-3.]))]:
            args=(source,target,np.array([2.3622,3.24,5.92]),geometry,200.,20.)
            _,_,time,g,h=stationary_terms(parameters,*args)
            for i in range(4):
                step=np.eye(4)[i]*1e-3
                plus=stationary_terms(parameters+step,*args);minus=stationary_terms(parameters-step,*args)
                self.assertAlmostEqual(g[i],(plus[2]-minus[2])/.002,places=7)
                np.testing.assert_allclose(h[:,i],(plus[3]-minus[3])/.002,rtol=2e-6,atol=1e-9)

    def test_plane_image_limit_with_unequal_wedge_and_steel(self):
        # A flat same-mode reflection unfolds into a direct transmitted ray to
        # the mirror target. This checks phase, absolute spreading and vector
        # reflection independently of the four-coordinate Fermat Hessian.
        source=[-12.,1.,-8.];target=np.array([7.,3.,10.]);mirror=target.copy();mirror[2]=40-target[2]
        for mode in ('P','T'):
            path=solve_paths(self.steel,self.wedge,source,target,mode,mode,geometry='plane')[0]
            direct=planar_path(self.steel,source,mirror,self.wedge.longitudinal,mode)
            g=transmitted_reflected_green(self.wedge,self.steel,path,4e6)['displacement_per_force_m_N']
            bare=transmitted_green(self.wedge,self.steel,direct,4e6)['displacement_per_force_m_N']
            di=np.array(direct['directions'][1]);do=di*np.array([1.,1.,-1.])
            expected=reflection_dyad(self.steel,di,do,[0,0,1],mode,mode,4e6)@bare
            self.assertLess(np.linalg.norm(g-expected)/np.linalg.norm(expected),1e-9)
            self.assertAlmostEqual(path['time_us'],direct['time_us'],places=9)

    def test_homogeneous_image_source_limit(self):
        source=np.array([-12.,0.,-8.]);target=np.array([7.,0.,10.])
        path=solve_paths(self.steel,self.steel,source,target,'P','P',geometry='plane')[0]
        delta=target*np.array([1.,1.,-1.])+np.array([0.,0.,40.])-source
        length=np.linalg.norm(delta)*.001;di=delta/np.linalg.norm(delta);do=di*np.array([1.,1.,-1.])
        expected=reflection_dyad(self.steel,di,do,[0,0,1],'P','P',4e6)*np.exp(2j*np.pi*4e6*length/self.steel.longitudinal)/(4*np.pi*self.steel.density*self.steel.longitudinal**2*length)
        g=transmitted_reflected_green(self.steel,self.steel,path,4e6)['displacement_per_force_m_N']
        self.assertLess(np.linalg.norm(g-expected)/np.linalg.norm(expected),1e-10)

    def test_cylinder_snell_visibility_and_rotation(self):
        for mi,mo in (('P','P'),('P','T'),('T','P'),('T','T')):
            path=solve_paths(self.steel,self.wedge,[208,0,-12],[190,2,0],mi,mo)[0]
            self.assertLess(max(path['snell_residuals_us_per_mm']),1e-8)
            self.assertLess(path['stationarity_residual_us_per_mm'],1e-10)
            self.assertTrue(np.isfinite(transmitted_reflected_green(self.wedge,self.steel,path,4e6)['displacement_per_force_m_N']).all())
            rotated=solve_paths(self.steel,self.wedge,[0,208,-12],[-2,190,0],mi,mo)[0]
            rotation=np.array([[0,-1,0],[1,0,0],[0,0,1]])
            a=transmitted_reflected_green(self.wedge,self.steel,path,4e6)['displacement_per_force_m_N']
            b=transmitted_reflected_green(self.wedge,self.steel,rotated,4e6)['displacement_per_force_m_N']
            np.testing.assert_allclose(b,rotation@a@rotation.T,rtol=1e-9,atol=1e-24)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):solve_paths(self.steel,self.wedge,[0,0,0],[190,0,0])
        with self.assertRaises(ValueError):solve_paths(self.steel,self.wedge,[208,0,0],[190,0,0],'X','T')

    def test_independent_reverse_coefficients_and_full_vector_reciprocity(self):
        for geometry,source,target in [('plane',[-12,1,-8],[7,3,10]),('cylinder',[208,0,-12],[190,2,0])]:
            for mi,mo in (('P','P'),('P','T'),('T','P'),('T','T')):
                path=solve_paths(self.steel,self.wedge,source,target,mi,mo,geometry=geometry)[0]
                forward=transmitted_reflected_green(self.wedge,self.steel,path,4e6)['displacement_per_force_m_N']
                reverse=reverse_reflected_transmitted_green(self.wedge,self.steel,path,4e6)
                self.assertLess(np.linalg.norm(forward-reverse['displacement_per_force_m_N'].T)/np.linalg.norm(forward),1e-10)
                self.assertAlmostEqual(path['time_us'],reverse['time_us'],places=12)

    def test_supercritical_sv_reflection_preserves_complex_phase(self):
        path=solve_paths(self.steel,self.wedge,[-45,0,-8],[7,0,10],'T','T',geometry='plane')[0]
        interface=solve(self.steel,'SV',path['reflection_incidence_deg'])
        self.assertTrue(interface['channels']['R_P']['evanescent'])
        self.assertGreater(abs(interface['channels']['R_SV']['imag']),.1)
        a=transmitted_reflected_green(self.wedge,self.steel,path,4e6)['displacement_per_force_m_N']
        b=reverse_reflected_transmitted_green(self.wedge,self.steel,path,4e6)['displacement_per_force_m_N']
        self.assertLess(np.linalg.norm(a-b.T)/np.linalg.norm(a),1e-10)


if __name__=='__main__':unittest.main()
