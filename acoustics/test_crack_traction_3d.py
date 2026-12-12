import unittest
import numpy as np
from acoustics.elastic_interface import Solid
from acoustics.crack_traction_3d import symbol
from acoustics.spectral_crack_2d import traction_symbols


class Traction3DTests(unittest.TestCase):
    solid=Solid(7850,5920,3240)

    def independent_symbol(self,q,f):
        # Solve six outgoing-wave amplitudes directly from displacement jump
        # and traction continuity, without using the closed-form crack symbol.
        s=self.solid;w=2*np.pi*f;mu=s.density*s.shear**2
        lam=s.density*(s.longitudinal**2-2*s.shear**2)
        r=np.linalg.norm(q);h=np.array(q)/r;n=np.array([0.,0.,1.])
        blocks=[]
        for sign in (1,-1):
            displacements=[];tractions=[]
            for mode in ('P','SV','SH'):
                speed=s.longitudinal if mode=='P' else s.shear;k=w/speed
                kz=sign*np.sqrt(complex(k*k-r*r))
                wave=np.array([*q,kz],complex)
                if mode=='P':pol=wave/k
                elif mode=='SV':pol=np.array([kz*h[0],kz*h[1],-r])/k
                else:pol=np.array([-h[1],h[0],0.])
                traction=1j*(lam*np.dot(wave,pol)*n+mu*(kz*pol+pol[2]*wave))
                displacements.append(pol);tractions.append(traction)
            blocks.append((np.array(displacements).T,np.array(tractions).T))
        up,tp=blocks[0];um,tm=blocks[1]
        system=np.block([[up,-um],[tp,-tm]])
        amplitudes=np.linalg.solve(system,np.vstack((np.eye(3),np.zeros((3,3)))))
        return tp@amplitudes[:3]

    def test_independent_outgoing_wave_boundary_system(self):
        k=2*np.pi*4e6/self.solid.shear
        for beta in (.1,.4,.7,.95,1.1,2.,5.):
            for angle in (.2,1.1):
                q=k*beta*np.array([np.cos(angle),np.sin(angle)])
                actual=symbol(self.solid,4e6,q);reference=self.independent_symbol(q,4e6)
                self.assertLess(np.linalg.norm(actual-reference)/np.linalg.norm(reference),2e-11)

    def test_normal_incidence_and_2d_reduction(self):
        s=self.solid;f=4e6;w=2*np.pi*f;k=w/s.shear;mu=s.density*s.shear**2
        np.testing.assert_allclose(symbol(s,f,[0,0]),.5j*s.density*w*np.diag([s.shear,s.shear,s.longitudinal]))
        beta=np.array([.2,.7,1.2,3.]);tx,tz=traction_symbols(beta,s)
        actual=symbol(s,f,np.stack((beta*k,np.zeros(4)),axis=-1))
        np.testing.assert_allclose(actual[:,0,0],-2*mu*k*tx)
        np.testing.assert_allclose(actual[:,2,2],-2*mu*k*tz)

    def test_reciprocity_rotation_static_limit(self):
        s=self.solid;f=4e6;k=2*np.pi*f/s.shear;mu=s.density*s.shear**2;xi=s.shear/s.longitudinal
        q=np.array([.3,.8])*k;t=symbol(s,f,q)
        np.testing.assert_allclose(t,t.T)
        np.testing.assert_allclose(t,symbol(s,f,-q))
        a=.7;rotation=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
        np.testing.assert_allclose(symbol(s,f,rotation[:2,:2]@q),rotation@t@rotation.T,rtol=1e-13,atol=1.)
        q=np.array([3.,4.])*k*10000
        r=np.linalg.norm(q);h=q/r
        expected=np.zeros((3,3));expected[:2,:2]=-mu*r*(.5*np.eye(2)+(.5-xi**2)*np.outer(h,h));expected[2,2]=-mu*r*(1-xi**2)
        np.testing.assert_allclose(symbol(s,f,q),expected,rtol=2e-5,atol=1.)

    def test_guards(self):
        for f,q in ((0,[0,0]),(4e6,[np.nan,0]),(4e6,[1,2,3])):
            with self.assertRaises(ValueError):symbol(self.solid,f,q)
