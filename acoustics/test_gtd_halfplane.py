import math
import unittest
import numpy as np
from gtd_halfplane import coefficient,diagnostics,diffracted_field,geometrical_field,exact_field

F=4e6;C=3240.
class HalfPlaneSH(unittest.TestCase):
    def test_sommerfeld_neumann_boundary(self):
        for face in (0.,360.):
            h=1e-3
            # Evaluate slightly inside the physical angular domain, including face.
            if face==0:
                derivative=(-3*exact_field(F,C,.02,55,0)+4*exact_field(F,C,.02,55,h)-exact_field(F,C,.02,55,2*h))/(2*math.radians(h))
            else:
                derivative=(3*exact_field(F,C,.02,55,360)-4*exact_field(F,C,.02,55,360-h)+exact_field(F,C,.02,55,360-2*h))/(2*math.radians(h))
            self.assertLess(abs(derivative),1e-5)

    def test_exact_helmholtz_equation(self):
        # Independent Cartesian finite differences away from cut/tip.
        k=2*math.pi*F/C;x=.008;y=.013;h=1e-7
        def u(x,y):return exact_field(F,C,math.hypot(x,y),55,math.degrees(math.atan2(y,x))%360)
        center=u(x,y)
        lap=(u(x+h,y)+u(x-h,y)+u(x,y+h)+u(x,y-h)-4*center)/h**2
        self.assertLess(abs(lap+k*k*center)/(k*k*abs(center)),1e-6)

    def test_gtd_matches_uniform_far_field_residual(self):
        for observed in (25.,70.,175.,245.,330.):
            errors=[]
            for kr in (1000,10000):
                radius=kr/(2*math.pi*F/C)
                expected=exact_field(F,C,radius,55,observed)-geometrical_field(F,C,radius,55,observed)
                actual=diffracted_field(F,C,radius,55,observed)
                errors.append(abs(actual-expected)/abs(expected))
            # Convergence toward the exact residual, including a direction nearer
            # a transition. A screening criterion is not a uniform error bound.
            self.assertLess(errors[1],.005)
            self.assertLess(errors[1],.12*errors[0])

    def test_reciprocity_scale_and_domain(self):
        a=coefficient(F,C,55,210);b=coefficient(F,C,210,55)
        self.assertAlmostEqual(abs(a-b),0)
        self.assertAlmostEqual(abs(coefficient(4*F,C,55,210)/a),.5)
        with self.assertRaises(ValueError):coefficient(F,C,55,125)
        with self.assertRaises(ValueError):diffracted_field(F,C,.02,55,125)
        self.assertFalse(diagnostics(F,C,.00001,55,70)['gtd_domain_accepted'])
        # Exact solution stays finite at the GTD reflected-transition pole.
        self.assertTrue(np.isfinite(exact_field(F,C,.02,55,125)))

if __name__=='__main__':unittest.main()
