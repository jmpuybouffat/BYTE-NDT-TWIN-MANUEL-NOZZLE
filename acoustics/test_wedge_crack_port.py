import unittest
import numpy as np
from scipy.special import roots_chebyu,eval_chebyu
from acoustics.elastic_interface import Solid
from acoustics.finite_crack_3d import prepare as prepare_crack
from acoustics.wedge_crack_port import prepare,transfer,synthesize
from acoustics.wedge_paths import incident_angle_deg


class WedgeCrackPortTests(unittest.TestCase):
    steel=Solid(7850,5920,3240)
    wedge=Solid(1050,2362.2,1100)  # Declared example elastic data.

    @classmethod
    def setUpClass(cls):
        alpha=np.deg2rad(incident_angle_deg(45,2362.2,3240))
        cls.span=8*np.tan(alpha)+10
        cls.arguments=dict(steel=cls.steel,wedge=cls.wedge,length_mm=1,width_mm=.75,
                           center_mm=[0,0,10],normal=[0,0,1],length_axis=[1,0,0],
                           sources_mm=[[-cls.span,0,-8]],polarizations=[[np.sin(alpha),0,np.cos(alpha)]],weights=[1],counts=(8,8))
        cls.illumination=prepare(**cls.arguments)
        cls.crack=prepare_crack(cls.steel,1,.75,4e6,(8,8),tail=40,retain_matrix=False)

    def test_coherent_modes_and_reciprocity(self):
        c=self.crack;a=self.illumination
        b=prepare(**dict(self.arguments,sources_mm=[[-self.span+1,0,-8]]))
        ab=transfer(c,a,b,components=True);ba=transfer(c,b,a)
        self.assertGreater(abs(ab['displacement_per_force_m_N']),0)
        self.assertLess(abs(ab['displacement_per_force_m_N']-ba['displacement_per_force_m_N'])/abs(ba['displacement_per_force_m_N']),1e-12)
        self.assertLess(abs(sum(ab['components'].values())-ab['displacement_per_force_m_N'])/abs(ab['displacement_per_force_m_N']),1e-12)
        mono=transfer(c,a,components=True)
        self.assertLess(abs(mono['components']['PT']-mono['components']['TP'])/abs(mono['displacement_per_force_m_N']),1e-12)
        self.assertGreater(mono['minimum_leg_wavelengths'],1)

    def test_emission_delay_round_trip_phase_and_projection_refinement(self):
        c=self.crack;reference=transfer(c,self.illumination)['displacement_per_force_m_N']
        delayed=prepare(**dict(self.arguments,excitation_delays_us=[.123]))
        actual=transfer(c,delayed)['displacement_per_force_m_N']
        expected=reference*np.exp(2j*np.pi*c.frequency_hz*2*.123e-6)
        self.assertLess(abs(actual-expected)/abs(expected),1e-12)
        fine=prepare(**dict(self.arguments,counts=(12,12)))
        value=transfer(c,fine)['displacement_per_force_m_N']
        self.assertLess(abs(value-reference)/abs(value),.001)

    def test_cylindrical_contact_uses_local_entry_normals(self):
        angle=np.pi/4
        cyl=prepare(self.steel,self.wedge,1,.75,[190,0,0],[np.cos(angle),0,-np.sin(angle)],[0,1,0],
                    [[208,0,-self.span]],[[-.86,0,np.sqrt(1-.86**2)]],[1],counts=(6,6),contact_geometry='cylinder')
        result=transfer(self.crack,cyl)
        self.assertTrue(np.isfinite(result['displacement_per_force_m_N']))
        self.assertGreater(abs(result['displacement_per_force_m_N']),0)
        self.assertEqual(cyl.contact_geometry,'cylinder')

    def test_homogeneous_longitudinal_limit_against_direct_radiation(self):
        c=self.crack;args=dict(self.arguments,wedge=self.steel)
        field=prepare(**args);actual=field.loads(c).sum(axis=0)
        x,wx=roots_chebyu(8);y,wy=roots_chebyu(8);xx,yy=np.meshgrid(x,y,indexing='ij')
        points=np.stack((xx.ravel()*.5,yy.ravel()*.375,np.full(xx.size,10.)),axis=-1)
        source=np.array(args['sources_mm'][0]);pol=np.array(args['polarizations'][0])
        delta=(points-source)*.001;r=np.linalg.norm(delta,axis=1);d=delta/r[:,None]
        k=2*np.pi*c.frequency_hz/self.steel.longitudinal
        mu=self.steel.density*self.steel.shear**2;lam=self.steel.density*(self.steel.longitudinal**2-2*self.steel.shear**2)
        amplitude=(d@pol)*np.exp(1j*k*r)/(4*np.pi*self.steel.density*self.steel.longitudinal**2*r)
        traction=1j*k*amplitude[:,None]*(lam*np.array([0.,0.,1.])+2*mu*d[:,2,None]*d)
        ux=np.array([eval_chebyu(i,x) for i in range(8)]);uy=np.array([eval_chebyu(i,y) for i in range(8)])
        expected=-.0005*.000375*np.einsum('mi,nj,ijc,i,j->cmn',ux,uy,traction.reshape(8,8,3),wx,wy,optimize=True).reshape(3,64)
        self.assertLess(np.linalg.norm(actual-expected)/np.linalg.norm(expected),1e-10)

    def test_broadband_and_geometry_guards(self):
        cracks=tuple(prepare_crack(self.steel,1,.75,float(f),(4,4),tail=30,retain_matrix=False) for f in np.linspace(3e6,5e6,9))
        # Short window tests synthesis wiring; full delayed echo needs a finer
        # grid and a longer declared clock in the offline benchmark.
        rf=synthesize(cracks,self.illumination,np.ones(9),np.linspace(0,1,101))
        self.assertFalse(rf['operator_connected']);self.assertFalse(rf['calibration_applied'])
        self.assertIn('WEDGE',rf['source'])
        with self.assertRaises(ValueError):prepare(**dict(self.arguments,sources_mm=[[0,0,1]]))
        wrong=prepare_crack(self.steel,2,.75,4e6,(4,4),tail=30,retain_matrix=False)
        with self.assertRaises(ValueError):self.illumination.loads(wrong)
