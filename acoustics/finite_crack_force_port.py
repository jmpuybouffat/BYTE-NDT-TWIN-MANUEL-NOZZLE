"""Reciprocal mechanical force port for the finite 3D crack equation.

All coordinates and force polarizations are in the crack's local xyz frame;
x/y lie in its finite plane, +z defines the physical displacement jump.
Exact full-space Green traction includes near fields. No wedge, wall, coupling
layer, attenuation or electronics. Scalar operator calibration is not reused.
"""
import math
import numpy as np
from scipy.special import roots_chebyu,eval_chebyu
from acoustics.green_traction import direct_traction

MODEL='FINITE_3D_RECTANGULAR_CRACK_EXACT_GREEN_INTERNAL_FORCE_PORT_V1'


def projected_load(crack,sources_mm,polarizations,weights,counts=None):
    """Negative incident traction projected on the sqrt-edge basis, N/N.

    weights sum to one: the sum of effective internal source forces defines a
    unit mechanical excitation. This is not a measured transducer aperture.
    """
    sources=np.asarray(sources_mm,float);pols=np.asarray(polarizations,float);weights=np.asarray(weights,float)
    if sources.ndim!=2 or sources.shape[1]!=3 or not len(sources) or pols.shape!=sources.shape or weights.shape!=(len(sources),):
        raise ValueError('Consistent nonempty source, polarization and weight arrays required')
    if not all(np.isfinite(v).all() for v in (sources,pols,weights)) or np.any(weights<0) or not np.isclose(weights.sum(),1,rtol=0,atol=1e-12):
        raise ValueError('Finite data and nonnegative unit-sum force weights required')
    if not np.allclose(np.linalg.norm(pols,axis=1),1,rtol=0,atol=1e-10):raise ValueError('Unit force polarizations required')
    a,b=crack.half_sizes_m;kT=2*np.pi*crack.frequency_hz/crack.solid.shear
    if counts is None:counts=tuple(max(32,2*n+8,math.ceil(4*kT*half)) for n,half in zip(crack.orders,(a,b)))
    if not isinstance(counts,tuple) or len(counts)!=2 or not all(isinstance(n,int) and 4<=n<=256 for n in counts):
        raise ValueError('Two real-space quadrature counts in [4,256] required')
    # Reject an effective source on the physical crack, including between nodes.
    if np.any((abs(sources[:,2])<1e-8)&(abs(sources[:,0])<=a*1000)&(abs(sources[:,1])<=b*1000)):
        raise ValueError('Effective force source intersects crack')
    x,wx=roots_chebyu(counts[0]);y,wy=roots_chebyu(counts[1])
    xx,yy=np.meshgrid(x,y,indexing='ij')
    points=np.stack((xx.ravel()*a*1000,yy.ravel()*b*1000,np.zeros(xx.size)),axis=-1)
    traction=np.zeros_like(points,dtype=complex)
    for source,pol,weight in zip(sources,pols,weights):
        traction+=weight*direct_traction(crack.solid,source,points,pol,[0,0,1],crack.frequency_hz)
    traction=traction.reshape(*counts,3)
    ux=np.array([eval_chebyu(i,x) for i in range(crack.orders[0])])
    uy=np.array([eval_chebyu(i,y) for i in range(crack.orders[1])])
    load=-a*b*np.einsum('mi,nj,ijc,i,j->cmn',ux,uy,traction,wx,wy,optimize=True)
    return load.reshape(3,math.prod(crack.orders))


def transfer(crack,sources_mm,polarizations,weights,receiver_sources_mm=None,receiver_polarizations=None,receiver_weights=None,counts=None):
    """Scattered received displacement/force in m/N, reciprocal bilinear port.

    The incident field's direct source-to-receiver displacement is excluded.
    No conjugation: the harmonic mechanical reciprocity product is bilinear.
    """
    transmit=projected_load(crack,sources_mm,polarizations,weights,counts)
    supplied=(receiver_sources_mm is not None,receiver_polarizations is not None,receiver_weights is not None)
    if any(supplied) and not all(supplied):raise ValueError('All receiver aperture arrays required together')
    receive=projected_load(crack,receiver_sources_mm,receiver_polarizations,receiver_weights,counts) if all(supplied) else transmit
    solution=crack.solve_load(transmit)
    return dict(model=MODEL,displacement_per_force_m_N=complex(-np.sum(receive*solution.coefficients)),
                orders=crack.orders,tail=crack.tail,frequency_hz=crack.frequency_hz,
                scope='UNBOUNDED_ISOTROPIC_SOLID_INTERNAL_MECHANICAL_FORCES_NO_WEDGE_NO_WALLS')


def transfer_global(crack,center_mm,normal,length_axis,sources_mm,polarizations,weights,counts=None):
    """Monostatic port in global coordinates, including all three flaw rotations.

    Material is isotropic: rotating the flaw changes projected source position
    and force polarization; it does not require rebuilding its frequency matrix.
    Changing length/width does require a new finite-surface solve. No pipe wall
    geometry is inferred or silently added by this coordinate transformation.
    """
    center=np.asarray(center_mm,float);n=np.asarray(normal,float);u=np.asarray(length_axis,float)
    if any(v.shape!=(3,) for v in (center,n,u)) or not np.isfinite([center,n,u]).all():
        raise ValueError('Finite crack center, normal and length-axis vectors required')
    if not np.isclose(np.linalg.norm(n),1) or not np.isclose(np.linalg.norm(u),1) or abs(n@u)>1e-10:
        raise ValueError('Orthonormal crack normal and length axis required')
    frame=np.column_stack((u,np.cross(n,u),n))
    sources=np.asarray(sources_mm,float);pols=np.asarray(polarizations,float)
    if sources.ndim!=2 or sources.shape[1]!=3 or pols.shape!=sources.shape:
        raise ValueError('Consistent source and polarization arrays required')
    return transfer(crack,(sources-center)@frame,pols@frame,weights,counts=counts)
