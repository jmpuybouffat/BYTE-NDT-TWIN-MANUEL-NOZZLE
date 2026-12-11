import unittest
import numpy as np
from elastic_interface import Solid
from cylindrical_elastic_3d import free_reflect, trace, first_wall
from cylindrical_paths import trace as meridional

S=Solid(7850,5920,3240)

class Cylindrical3D(unittest.TestCase):
    def test_meridional_matches_previous_solver(self):
        for mode,old in [('P','P'),('T','SV')]:
            for angle in (0,20,45,65):
                a=trace(S,azimuth_deg=0,angle_deg=angle,mode=mode,max_reflections=2)
                b=meridional(S,200,20,-100,angle,old,2)
                aa=sorted([(q['mode'],round(q['end_time_us'],8),round(q['energy_fraction'],9)) for q in a['segments']])
                bb=sorted([('T' if q['mode']=='SV' else 'P',round(q['end_time_us'],8),round(q['energy_fraction'],9)) for q in b['segments']])
                self.assertEqual(aa,bb)

    def test_skew_energy_and_polarization(self):
        for mode in ('P','T'):
            for pol in ('SV','SH'):
                for heading in (0,20,50,90):
                    for angle in (20,45,65):
                        r=trace(S,mode=mode,polarization=pol,heading_deg=heading,angle_deg=angle,max_reflections=3)
                        self.assertAlmostEqual(r['terminal_energy']+r['discarded_energy'],1,places=10)
                        for q in r['segments']:
                            d=np.array(q['direction']);v=np.array(q['displacement_real'])+1j*np.array(q['displacement_imag'])
                            if q['mode']=='T':self.assertLess(abs(np.dot(d,v)),1e-10*max(1,np.linalg.norm(v)))
                            else:self.assertLess(np.linalg.norm(v-np.dot(v,d)*d),1e-10*max(1,np.linalg.norm(v)))
                            if q['hit']!='axial_domain_exit':self.assertAlmostEqual(np.linalg.norm(q['end_mm'][:2]),180 if q['hit']=='inner' else 200,places=8)

    def test_normal_physical_displacement_and_total_reflection(self):
        for mode,v in [('P',[0,0,1]),('T',[1,0,0]),('T',[0,1,0])]:
            r=free_reflect(S,mode,[0,0,1],v,[0,0,1]);self.assertEqual(len(r['branches']),1)
            np.testing.assert_allclose(r['branches'][0]['displacement'],v,atol=1e-12)
        r=trace(S,azimuth_deg=0,heading_deg=0,angle_deg=45,mode='T',max_reflections=1)
        self.assertEqual({q['mode'] for q in r['segments']},{'T'})
        self.assertTrue(r['segments'][1]['history'][0]['converted_p_evanescent'])

    def test_rotational_covariance(self):
        a=trace(S,azimuth_deg=0,heading_deg=40,angle_deg=30)
        b=trace(S,azimuth_deg=90,heading_deg=40,angle_deg=30)
        self.assertEqual(len(a['segments']),len(b['segments']))
        rotation=np.array([[0,-1,0],[1,0,0],[0,0,1]])
        for x,y in zip(a['segments'],b['segments']):
            np.testing.assert_allclose(rotation@x['end_mm'],y['end_mm'],atol=1e-8)
            self.assertAlmostEqual(x['energy_fraction'],y['energy_fraction'],places=10)

    def test_mixed_transverse_flux(self):
        angle=np.radians(25);d=[np.sin(angle),0,np.cos(angle)];v=np.array([np.cos(angle),0,-np.sin(angle)])+1j*np.array([0,1,0])
        r=free_reflect(S,'T',d,v,[0,0,1]);self.assertAlmostEqual(r['energy_sum'],1,places=12)

    def test_invalid(self):
        with self.assertRaises(ValueError):trace(S,thickness_mm=300)
        with self.assertRaises(ValueError):free_reflect(S,'T',[0,0,1],[0,0,1],[0,0,1])
        self.assertIsNone(first_wall([200,0,0],[0,0,1],200,180))

if __name__=='__main__':unittest.main()
