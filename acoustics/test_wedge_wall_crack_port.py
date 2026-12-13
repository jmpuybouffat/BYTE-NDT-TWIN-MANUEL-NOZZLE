import unittest
from dataclasses import replace
import numpy as np
from acoustics.elastic_interface import Solid
from acoustics.finite_crack_3d import prepare as prepare_crack
from acoustics.wedge_crack_port import prepare as direct,transfer as direct_transfer
from acoustics.wedge_wall_crack_port import prepare,transfer


class WedgeWallCrackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.steel=Solid(7850,5920,3240);cls.wedge=Solid(1050,2362.2,1100)
        args=dict(steel=cls.steel,wedge=cls.wedge,length_mm=1,width_mm=.75,center_mm=[190,0,0],
                  normal=[2**-.5,0,-2**-.5],length_axis=[0,1,0],sources_mm=[[208,0,-16]],
                  polarizations=[[-.86,0,np.sqrt(1-.86**2)]],weights=[1],counts=(6,6),contact_geometry='cylinder')
        cls.field=direct(**args);cls.wall=prepare(cls.field)
        cls.other=prepare(direct(**dict(args,sources_mm=[[208,0,-15.5]])))
        cls.crack=prepare_crack(cls.steel,1,.75,4e6,(6,6),tail=35,retain_matrix=False)

    def test_direct_is_unchanged_and_four_families_sum_coherently(self):
        result=transfer(self.crack,self.wall)
        reference=direct_transfer(self.crack,self.field)['displacement_per_force_m_N']
        self.assertAlmostEqual(abs(result['components']['DD']-reference)/abs(reference),0,places=12)
        self.assertGreater(abs(result['components']['RR']),0)
        self.assertEqual(sum(result['components'].values()),result['displacement_per_force_m_N'])
        self.assertLess(abs(result['components']['DR']-result['components']['RD'])/abs(reference),1e-12)
        # Solve once with the complete coherent incident/receiver load as an
        # independent algebraic check of the four-family decomposition.
        load=self.wall.direct.loads(self.crack).sum(axis=0)+self.wall.reflected.loads(self.crack).sum(axis=0)
        full=-np.sum(load*self.crack.solve_load(load).coefficients)
        self.assertLess(abs(full-result['displacement_per_force_m_N'])/max(abs(full),abs(reference)),1e-12)
        self.assertFalse(self.wall.statistics['bare_backwall_echo_included'])

    def test_distinct_ports_reciprocity_and_emission_delay(self):
        a=transfer(self.crack,self.wall,self.other)['displacement_per_force_m_N']
        b=transfer(self.crack,self.other,self.wall)['displacement_per_force_m_N']
        self.assertLess(abs(a-b)/abs(a),1e-12)
        delay=.123e-6
        moved=replace(self.wall,direct=replace(self.field,term_delays_s=self.field.term_delays_s+delay),
                      reflected=replace(self.wall.reflected,term_delays_s=self.wall.reflected.term_delays_s+delay))
        base=transfer(self.crack,self.wall)['displacement_per_force_m_N']
        expected=base*np.exp(2j*np.pi*self.crack.frequency_hz*2*delay)
        actual=transfer(self.crack,moved)['displacement_per_force_m_N']
        self.assertLess(abs(actual-expected)/abs(expected),1e-12)

    def test_selected_double_skip_is_coherent_and_preserves_direct_response(self):
        wall=prepare(self.field,reflection_count=3)
        self.assertEqual(wall.statistics['reflections_per_reflected_leg'],3)
        self.assertEqual(len(wall.statistics['reflected_rays_by_mode']),16)
        self.assertEqual(wall.statistics['omitted_reflection_counts'],[1,2])
        self.assertGreater(wall.reflected.term_delays_s.min(),self.wall.reflected.term_delays_s.min())
        result=transfer(self.crack,wall)
        reference=direct_transfer(self.crack,self.field)['displacement_per_force_m_N']
        self.assertLess(abs(result['components']['DD']-reference)/abs(reference),1e-12)
        load=wall.direct.loads(self.crack).sum(axis=0)+wall.reflected.loads(self.crack).sum(axis=0)
        expected=-np.sum(load*self.crack.solve_load(load).coefficients)
        self.assertLess(abs(result['displacement_per_force_m_N']-expected)/abs(expected),1e-12)
        self.assertLess(abs(result['components']['DR']-result['components']['RD'])/abs(reference),1e-12)
        self.assertIn('THREE_WALL_REFLECTIONS',result['model'])

    def test_plane_slab_requires_explicit_thickness_and_complete_contained_crack(self):
        field=direct(self.steel,self.wedge,1,.75,[0,0,10],[0,0,1],[1,0,0],
                     [[-12,0,-8]],[[0,0,1]],[1],counts=(4,4))
        with self.assertRaises(ValueError):prepare(field)
        with self.assertRaises(ValueError):prepare(field,thickness_mm=9.)
        prepared=prepare(field,thickness_mm=20.)
        self.assertEqual(prepared.statistics['node_count'],16)
        self.assertGreater(prepared.reflected.term_delays_s.min(),field.term_delays_s.min())


if __name__=='__main__':unittest.main()
