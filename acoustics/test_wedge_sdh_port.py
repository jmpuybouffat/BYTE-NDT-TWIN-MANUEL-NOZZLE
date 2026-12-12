import unittest
import numpy as np
from scipy.integrate import quad
from acoustics.elastic_interface import Solid
from acoustics.wedge_paths import incident_angle_deg
from acoustics.wedge_sdh_port import prepare
from acoustics.cavity_cylinder import modal_solution,pulse_echo_per_length

class WedgeSDHPort(unittest.TestCase):
    steel=Solid(7850,5920,3240)
    wedge=Solid(1050,2362.2,1100)

    def arguments(self):
        alpha=np.radians(incident_angle_deg(45,self.wedge.longitudinal,self.steel.shear))
        return dict(steel=self.steel,wedge=self.wedge,center_mm=[0,0,10],axis=[0,1,0],
                    radius_mm=1.5,length_mm=10,sources_mm=[[-8*np.tan(alpha)-10,0,-8]],
                    polarizations=[[np.sin(alpha),0,np.cos(alpha)]],weights=[1],mode='T')

    def test_coherent_source_splitting_and_delay(self):
        args=self.arguments();f=4e6
        a=prepare(**args,nodes=32).evaluate(f)['displacement_per_force_m_N']
        split=dict(args,sources_mm=args['sources_mm']*2,polarizations=args['polarizations']*2,weights=[.5,.5])
        b=prepare(**split,nodes=32).evaluate(f)['displacement_per_force_m_N']
        self.assertGreater(abs(a),0)
        np.testing.assert_allclose(b,a,rtol=1e-12,atol=1e-30)
        c=prepare(**args,nodes=32,excitation_delays_us=[.123]).evaluate(f)['displacement_per_force_m_N']
        np.testing.assert_allclose(c,a*np.exp(2j*np.pi*f*2*.123e-6),rtol=1e-12,atol=1e-30)

    def test_axial_quadrature_refinement(self):
        args=self.arguments()
        a=prepare(**args,nodes=32);b=prepare(**args,nodes=64)
        for f in [3e6,4e6,5e6]:
            v=a.evaluate(f)['displacement_per_force_m_N'];ref=b.evaluate(f)['displacement_per_force_m_N']
            self.assertLess(abs(v-ref)/abs(ref),1e-8)
        self.assertAlmostEqual(b.central_steel_path_mm,10*np.sqrt(2),places=10)
        self.assertFalse(b.evaluate(4e6)['operator_connected'])

    def test_homogeneous_point_force_limit_against_direct_radiation_integral(self):
        s=self.steel;source=np.array([-20.,0,-8]);center=np.array([0.,0,10.]);pol=(center-source)/np.linalg.norm(center-source)
        args=dict(steel=s,wedge=s,center_mm=center,axis=[0,1,0],radius_mm=1.5,length_mm=10,
                  sources_mm=[source],polarizations=[pol],weights=[1],mode='P',nodes=64)
        f=4e6;actual=prepare(**args).evaluate(f)['displacement_per_force_m_N']
        k=2*np.pi*f/s.longitudinal
        def integrand(y_m):
            delta=(center-source)*.001+np.array([0,y_m,0]);r=np.linalg.norm(delta);d=delta/r
            field=(d@pol)**2*np.exp(1j*k*r)/(4*np.pi*s.density*s.longitudinal**2*r)
            return field*field
        real=quad(lambda y:integrand(y).real,-.005,.005,epsabs=1e-40,epsrel=1e-11)[0]
        imag=quad(lambda y:integrand(y).imag,-.005,.005,epsabs=1e-40,epsrel=1e-11)[0]
        scattering=pulse_echo_per_length(modal_solution(s,1.5,f,'P'))
        expected=-4*np.pi*s.density*s.longitudinal**2*scattering*complex(real,imag)
        self.assertLess(abs(actual-expected)/abs(expected),1e-10)

    def test_nonperpendicular_axis_and_invalid_source_are_refused(self):
        args=self.arguments()
        with self.assertRaises(ValueError):prepare(**dict(args,axis=[1,0,0]))
        with self.assertRaises(ValueError):prepare(**dict(args,weights=[2]))
        with self.assertRaises(ValueError):prepare(**dict(args,sources_mm=[[0,0,1]]))

if __name__=='__main__':unittest.main()
