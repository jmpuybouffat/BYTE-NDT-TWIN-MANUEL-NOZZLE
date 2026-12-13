import itertools
import unittest
import numpy as np
from acoustics.elastic_interface import Solid
from acoustics.wedge_paths import planar_path,transmitted_green
from acoustics.wedge_reflected_paths import solve_paths,transmitted_reflected_green
from acoustics.reflected_green import reflection_dyad
from acoustics.wedge_multireflection import terms,solve_paths_batch,green


class MultipleWallTests(unittest.TestCase):
    steel=Solid(7850,5920,3240)
    wedge=Solid(1050,2362.2,1100)

    def test_eight_coordinate_derivatives(self):
        for geometry,source,target,p in [
            ('plane',[-12,1,-8],[7,3,10],[-8,2,-4,2,0,3,4,4]),
            ('cylinder',[208,0,-12],[190,2,20],[1,-10,2,-2,3,6,4,15])]:
            args=(np.array(source),np.array([target]),np.array([2.3622,3.24,5.92,3.24,3.24]),geometry,200.,20.)
            parameters=np.array([p],float);_,time,g,h=terms(parameters,*args)
            for i in range(8):
                step=np.eye(8)[i:i+1]*1e-3
                plus=terms(parameters+step,*args);minus=terms(parameters-step,*args)
                np.testing.assert_allclose(g[:,i],(plus[1]-minus[1])/.002,rtol=2e-6,atol=1e-9)
                np.testing.assert_allclose(h[:,:,i],(plus[2]-minus[2])/.002,rtol=2e-6,atol=1e-9)

    def test_single_reflection_matches_independent_existing_solver(self):
        for geometry,source,target in [('plane',[-12,1,-8],[7,3,10]),('cylinder',[208,0,-12],[190,2,0])]:
            for modes in itertools.product(('P','T'),repeat=2):
                old=solve_paths(self.steel,self.wedge,source,target,*modes,geometry=geometry)[0]
                new=solve_paths_batch(self.steel,self.wedge,source,[target],modes,geometry=geometry)[0][0]
                self.assertAlmostEqual(old['time_us'],new['time_us'],places=9)
                a=transmitted_reflected_green(self.wedge,self.steel,old,4e6)['displacement_per_force_m_N']
                b=green(self.wedge,self.steel,new,4e6)['displacement_per_force_m_N']
                self.assertLess(np.linalg.norm(a-b)/np.linalg.norm(a),1e-8)

    def test_double_skip_absolute_plane_image_limit(self):
        source=[-12,1,-8];target=np.array([7.,3.,10.]);mirror=target.copy();mirror[2]=80-target[2]
        for mode in ('P','T'):
            path=solve_paths_batch(self.steel,self.wedge,source,[target],[mode]*4,geometry='plane')[0][0]
            direct=planar_path(self.steel,source,mirror,self.wedge.longitudinal,mode)
            expected=transmitted_green(self.wedge,self.steel,direct,4e6)['displacement_per_force_m_N']
            for i,normal in enumerate(path['reflection_normals']):
                expected=reflection_dyad(self.steel,path['directions'][i+1],path['directions'][i+2],normal,mode,mode,4e6)@expected
            computed=green(self.wedge,self.steel,path,4e6)['displacement_per_force_m_N']
            self.assertAlmostEqual(path['time_us'],direct['time_us'],places=9)
            self.assertLess(np.linalg.norm(computed-expected)/np.linalg.norm(expected),1e-8)

    def test_double_skip_mode_conversions_independent_reciprocity(self):
        for geometry,source,target in [('plane',[-12,1,-8],[7,3,10]),('cylinder',[208,0,-12],[190,2,20])]:
            found=0
            for modes in itertools.product(('P','T'),repeat=4):
                paths=solve_paths_batch(self.steel,self.wedge,source,[target],modes,geometry=geometry)[0]
                for path in paths:
                    forward=green(self.wedge,self.steel,path,4e6)['displacement_per_force_m_N']
                    reverse=green(self.wedge,self.steel,path,4e6,reverse=True)['displacement_per_force_m_N']
                    self.assertLess(np.linalg.norm(forward-reverse.T)/np.linalg.norm(forward),1e-8)
                    self.assertLess(max(path['snell_residuals_us_per_mm']),1e-8)
                    found+=1
            self.assertEqual(found,16)

    def test_invalid_inputs(self):
        for modes in [[],['T'],['T']*5,['T','X']]:
            with self.assertRaises(ValueError):solve_paths_batch(self.steel,self.wedge,[208,0,0],[[190,0,0]],modes)


if __name__=='__main__':unittest.main()
