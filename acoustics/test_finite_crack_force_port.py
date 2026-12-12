import unittest
import numpy as np
from acoustics.elastic_interface import Solid
from acoustics.finite_crack_3d import prepare
from acoustics.finite_crack_force_port import transfer,projected_load,transfer_global


class FiniteCrackForcePortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.crack=prepare(Solid(7850,5920,3240),2,1.5,1e6,(6,6),tail=40)

    def test_bistatic_mechanical_reciprocity(self):
        c=self.crack;a=[[.3,.2,-8]];b=[[-.5,1.,-10]]
        pa=[[1,0,0]];pb=[[0,0,1]]
        ab=transfer(c,a,pa,[1],b,pb,[1])['displacement_per_force_m_N']
        ba=transfer(c,b,pb,[1],a,pa,[1])['displacement_per_force_m_N']
        self.assertGreater(abs(ab),0)
        self.assertLess(abs(ab-ba)/abs(ab),1e-12)

    def test_real_space_projection_convergence_and_coherent_aperture(self):
        c=self.crack;a=[[.3,.2,-8]];p=[[0,0,1]]
        low=projected_load(c,a,p,[1],(24,24));high=projected_load(c,a,p,[1],(40,40))
        self.assertLess(np.linalg.norm(low-high)/np.linalg.norm(high),1e-11)
        b=[[-.5,1.,-10]]
        combined=projected_load(c,a+b,p+p,[.3,.7])
        np.testing.assert_allclose(combined,.3*projected_load(c,a,p,[1])+.7*projected_load(c,b,p,[1]),rtol=1e-12,atol=1e-18)
        original=transfer(c,a,p,[1])['displacement_per_force_m_N']
        moved=transfer(c,b,p,[1])['displacement_per_force_m_N']
        self.assertGreater(abs(original-moved)/abs(original),.01)

    def test_geometry_scale_of_physical_force_port(self):
        # G scales as 1/length for geometrically similar dynamic systems.
        c=self.crack;half=prepare(c.solid,1,.75,2e6,(6,6),tail=40)
        one=transfer(c,[[.3,.2,-8]],[[0,0,1]],[1])['displacement_per_force_m_N']
        two=transfer(half,[[.15,.1,-4]],[[0,0,1]],[1])['displacement_per_force_m_N']
        self.assertLess(abs(two/(2*one)-1),1e-10)

    def test_received_phase_against_far_field_representation(self):
        c=self.crack;source=[[.3,.2,-8]];polarization=[[0,0,1]]
        solution=c.solve_load(projected_load(c,source,polarization,[1]))
        d=np.array([.2,.3,np.sqrt(.87)]);receiver_pol=np.array([1.,0.,1.])/np.sqrt(2)
        fields=solution.far_field(d[None,:]);errors=[]
        for radius in (100.,200.):  # metres, source/receiver API below uses mm
            predicted=sum(np.exp(2j*np.pi*c.frequency_hz*radius/speed)/radius*(fields[mode][0]@receiver_pol)
                          for mode,speed in (('L',c.solid.longitudinal),('T',c.solid.shear)))
            received=transfer(c,source,polarization,[1],[d*radius*1000],[receiver_pol],[1])['displacement_per_force_m_N']
            errors.append(abs(received-predicted)/abs(predicted))
        # Far field omits O(1/r) relative near-field and curvature terms.
        self.assertLess(errors[0],1e-4)
        self.assertLess(errors[1]/errors[0],.6)

    def test_global_rotation_covariance_and_flaw_orientation_change(self):
        c=self.crack;source=np.array([[.3,.2,-8.]]);pol=np.array([[0.,0.,1.]])
        original=transfer_global(c,[0,0,0],[0,0,1],[1,0,0],source,pol,[1])['displacement_per_force_m_N']
        angle=.4;r=np.array([[np.cos(angle),0,np.sin(angle)],[0,1,0],[-np.sin(angle),0,np.cos(angle)]])
        shifted=np.array([5.,-4.,2.])
        rotated=transfer_global(c,shifted,r[:,2],r[:,0],source@r.T+shifted,pol@r.T,[1])['displacement_per_force_m_N']
        self.assertLess(abs(rotated-original)/abs(original),1e-12)
        changed=transfer_global(c,[0,0,0],r[:,2],r[:,0],source,pol,[1])['displacement_per_force_m_N']
        self.assertGreater(abs(changed-original)/abs(original),.01)

    def test_guards(self):
        c=self.crack
        with self.assertRaises(ValueError):projected_load(c,[[0,0,0]],[[0,0,1]],[1])
        with self.assertRaises(ValueError):projected_load(c,[[0,0,-8]],[[0,0,1]],[.5])
        with self.assertRaises(ValueError):transfer(c,[[0,0,-8]],[[0,0,1]],[1],receiver_sources_mm=[[0,0,-9]])
