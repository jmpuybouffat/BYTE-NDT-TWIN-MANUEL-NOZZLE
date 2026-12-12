"""Coherent rectangular internal-force aperture; not a piezoelectric model.

Gauss–Legendre surface quadrature in a plane normal to the force direction.
Weights sum to one: changing aperture size does not change total force.
No multi-Gaussian expansion, electrical response or measured directivity implied.
"""
import numpy as np
from numpy.polynomial.legendre import leggauss


def rectangular_aperture(center_mm, normal, width_axis, width_mm, height_mm, order=5):
    center, n, u = [np.asarray(v, float) for v in (center_mm, normal, width_axis)]
    if any(v.shape != (3,) for v in (center,n,u)) or not np.isfinite([center,n,u]).all():
        raise ValueError('Finite aperture frame required')
    if not np.isclose(n@n,1) or not np.isclose(u@u,1) or abs(n@u)>1e-10:
        raise ValueError('Orthonormal aperture frame required')
    if not np.isfinite([width_mm,height_mm]).all() or min(width_mm,height_mm)<=0:
        raise ValueError('Positive aperture dimensions required')
    if type(order) is not int or not 1<=order<=15:
        raise ValueError('Quadrature order in [1,15] required')
    v=np.cross(n,u)
    x,w=leggauss(order);xx,yy=np.meshgrid(x,x,indexing='ij')
    points=center+(xx.ravel()*width_mm/2)[:,None]*u+(yy.ravel()*height_mm/2)[:,None]*v
    weights=np.outer(w,w).ravel()/4
    return points,np.tile(n,(len(points),1)),weights
