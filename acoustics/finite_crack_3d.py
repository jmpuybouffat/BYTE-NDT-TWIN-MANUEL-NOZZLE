"""Finite rectangular traction-free crack: 3D spectral Galerkin research solver.

Homogeneous isotropic full space, no wedge, walls, junction or electronics.
The product sqrt-edge Chebyshev basis is zero outside the rectangle. Corner
behaviour is approximated by basis refinement, not asserted to be exact.
Exp(-i omega t); physical upper-minus-lower displacement jump, SI internally.
Basis order, angular quadrature and spectral-tail convergence must be checked
for each geometry/frequency. This module does not replace operator RF.
"""
from dataclasses import dataclass
import math
import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scipy.special import eval_chebyu
from acoustics.spectral_crack_2d import basis_transform,_interval
from acoustics.crack_traction_3d import symbol


def _transforms(orders,q,a,b):
    x=basis_transform(orders[0],q[:,0],a)
    y=basis_transform(orders[1],q[:,1],b)
    return (x[:,None,:]*y[None,:,:]).reshape(math.prod(orders),len(q))



def _quadrature(solid,a,b,frequency_hz,tail,quadrature_scale):
    k=2*np.pi*frequency_hz/solid.shear;xi=solid.shear/solid.longitudinal
    theta,wt=_interval(math.ceil(max(80,tail*max(a,b)/min(a,b))*quadrature_scale),0,np.pi/2)
    z,w=_interval(math.ceil(100*quadrature_scale),0,np.pi/2)
    b1=xi*np.sin(z);w1=w*xi*np.cos(z)
    b2=xi+(1-xi)*np.sin(z)**2;w2=w*2*(1-xi)*np.sin(z)*np.cos(z)
    top=max(2.,tail/(min(a,b)*k))
    z,w=_interval(math.ceil(max(160,k*max(a,b)*top*2)*quadrature_scale),0,np.sqrt(top-1))
    b3=1+z*z;w3=2*z*w
    radius=np.r_[b1,b2,b3]*k;wr=np.r_[w1,w2,w3]*k
    q=np.stack(((radius[:,None]*np.cos(theta)).ravel(),(radius[:,None]*np.sin(theta)).ravel()),axis=-1)
    weights=(radius[:,None]*wr[:,None]*wt[None,:]).ravel()/(2*np.pi)**2
    return q,weights

@dataclass(frozen=True)
class Crack:
    solid: object
    length_mm: float
    width_mm: float
    frequency_hz: float
    orders: tuple
    tail: float
    quadrature_scale: float
    matrix: object
    factors: object

    @property
    def half_sizes_m(self):return self.length_mm*.0005,self.width_mm*.0005

    def transforms(self,q):
        q=np.asarray(q,float)
        if q.ndim!=2 or q.shape[1]!=2 or not np.isfinite(q).all():
            raise ValueError('Finite (count,2) tangential wavevectors required')
        return _transforms(self.orders,q,*self.half_sizes_m)

    def solve_plane_wave(self,direction,polarization,mode):
        """Unit incident displacement with fixed global polarization axes.

        direction is propagation direction, not direction toward source.
        polarization is a real unit vector; mode L or T. Shear can be any
        transverse axis, so all three elastic displacement components are kept.
        """
        d=np.asarray(direction,float);e=np.asarray(polarization,float)
        if d.shape!=(3,) or e.shape!=(3,) or not np.isfinite([d,e]).all():
            raise ValueError('Finite direction and polarization vectors required')
        if mode not in ('L','T') or not np.isclose(np.linalg.norm(d),1) or not np.isclose(np.linalg.norm(e),1):
            raise ValueError('L or T mode and unit vectors required')
        if (mode=='L' and not np.isclose(abs(d@e),1)) or (mode=='T' and abs(d@e)>1e-8):
            raise ValueError('Polarization must agree with the declared wave mode')
        s=self.solid;mu=s.density*s.shear**2;lam=s.density*(s.longitudinal**2-2*s.shear**2)
        speed=s.longitudinal if mode=='L' else s.shear;k=2*np.pi*self.frequency_hz/speed
        normal=np.array([0.,0.,1.])
        traction=1j*k*(lam*(d@e)*normal+mu*(d[2]*e+e[2]*d))
        load=-traction[:,None]*self.transforms(np.array([-k*d[:2]]))[:,0][None,:]
        solved=self.solve_load(load)
        return Solution(self,solved.coefficients,(traction,k*d[:2]))

    def solve_load(self,load):
        """Solve projected negative incident traction (N per basis), no conjugate."""
        load=np.asarray(load,complex);count=math.prod(self.orders)
        if load.shape!=(3,count) or not np.isfinite(load).all():
            raise ValueError('Finite projected load of shape (3,basis_count) required')
        flat=np.empty(3*count,complex)
        for indices,lu,pivots in self.factors:
            flat[indices]=lu_solve((lu,pivots),load.ravel()[indices])
        coefficients=flat.reshape(3,count)
        coefficients.flags.writeable=False
        return Solution(self,coefficients)


@dataclass(frozen=True)
class Solution:
    crack: Crack
    coefficients: object
    incident: object = None

    def opening(self,points_mm):
        points=np.asarray(points_mm,float)
        if points.ndim!=2 or points.shape[1]!=2 or not np.isfinite(points).all():
            raise ValueError('Finite (count,2) in-plane points required')
        a,b=self.crack.half_sizes_m;x,y=points.T*.001/np.array([[a],[b]])
        inside=(abs(x)<1)&(abs(y)<1)
        out=np.zeros((len(points),3),complex)
        bx=np.array([eval_chebyu(i,x[inside]) for i in range(self.crack.orders[0])])*np.sqrt(1-x[inside]**2)
        by=np.array([eval_chebyu(i,y[inside]) for i in range(self.crack.orders[1])])*np.sqrt(1-y[inside]**2)
        basis=(bx[:,None,:]*by[None,:,:]).reshape(math.prod(self.crack.orders),-1)
        out[inside]=(self.coefficients@basis).T
        return out

    def face_residual(self,points_mm):
        """Pointwise free-face traction reconstructed independently of weak matrix.

        Strictly interior points only; no endpoint stress assertion is made.
        Requires the incident plane wave used to solve the equation.
        """
        if self.incident is None:raise ValueError('Incident plane wave required')
        c=self.crack;points=np.asarray(points_mm,float)*.001
        if points.ndim!=2 or points.shape[1]!=2 or not len(points) or not np.isfinite(points).all():
            raise ValueError('Finite nonempty (count,2) points required')
        a,b=c.half_sizes_m;x,y=points.T/np.array([[a],[b]])
        if np.any(abs(x)>=1) or np.any(abs(y)>=1):raise ValueError('Strict interior points required')
        nx,ny=c.orders;coef=self.coefficients.reshape(3,nx,ny)
        ux=np.array([eval_chebyu(i,x) for i in range(nx)])
        uy=np.array([eval_chebyu(i,y) for i in range(ny)])
        bx=ux*np.sqrt(1-x*x);by=uy*np.sqrt(1-y*y)
        dx=ux*(np.arange(nx)+1)[:,None]/a;dy=uy*(np.arange(ny)+1)[:,None]/b
        sx=np.einsum('cmn,mp,np->cp',coef,dx,by)
        sy=np.einsum('cmn,mp,np->cp',coef,bx,dy)
        solid=c.solid;mu=solid.density*solid.shear**2;v=1-(solid.shear/solid.longitudinal)**2
        traction=-mu*np.array([v*sx[0]+.5*sy[0],.5*sx[1]+v*sy[1],v*(sx[2]+sy[2])])
        q,weights=_quadrature(solid,a,b,c.frequency_hz,c.tail,c.quadrature_scale)
        for start in range(0,len(q),8192):
            positive=q[start:start+8192];qw=weights[start:start+8192]
            transform=c.transforms(positive);qx,qy=positive.T
            base=symbol(solid,c.frequency_hz,positive).copy()
            base[:,0,0]+=mu*(v*qx+.5*qy)
            base[:,1,1]+=mu*(.5*qx+v*qy)
            base[:,2,2]+=mu*v*(qx+qy)
            ix,iy=np.indices(c.orders)
            for sign_x,sign_y in ((1,1),(1,-1),(-1,1),(-1,-1)):
                wave=positive*np.array([sign_x,sign_y])
                correction=base.copy()
                correction[:,0,1]*=sign_x*sign_y;correction[:,1,0]*=sign_x*sign_y
                parity=(sign_x**ix*sign_y**iy).ravel()
                opening=((self.coefficients*parity)@transform).T
                response=np.einsum('qij,qj->qi',correction,opening)
                traction+=(qw[:,None]*response).T@np.exp(1j*wave@points.T)
        incident_traction,incident_q=self.incident
        incident=incident_traction[:,None]*np.exp(1j*incident_q@points.T)
        residual=traction+incident
        return dict(relative_max=float(np.max(np.linalg.norm(residual,axis=0))/np.linalg.norm(incident_traction)),
                    relative_l2=float(np.linalg.norm(residual)/np.linalg.norm(incident)),
                    residual_pa=residual.T,incident_traction_pa=incident.T)

    def far_field(self,directions):
        """Displacement amplitudes f: u(r*d) ~ exp(i*k*r)*f(d)/r.

        Units m² for coefficients representing a physical displacement in m.
        L/T outputs are global vectors (T includes both transverse axes).
        This is a full-space crack radiation amplitude, not an electrical A-scan.
        """
        d=np.asarray(directions,float)
        if d.ndim!=2 or d.shape[1]!=3 or not np.isfinite(d).all() or not np.allclose(np.linalg.norm(d,axis=1),1):
            raise ValueError('Finite (count,3) unit outgoing directions required')
        c=self.crack;s=c.solid;mu=s.density*s.shear**2;lam=s.density*(s.longitudinal**2-2*s.shear**2)
        normal=np.array([0.,0.,1.]);out={}
        for mode,speed in (('L',s.longitudinal),('T',s.shear)):
            k=2*np.pi*c.frequency_hz/speed
            opening=(self.coefficients@c.transforms(k*d[:,:2])).T
            dot=np.sum(d*opening,axis=1)
            if mode=='L':value=d*(lam*opening[:,2]+2*mu*d[:,2]*dot)[:,None]
            else:
                value=mu*(d[:,2,None]*opening+dot[:,None]*normal)
                value-=d*np.sum(d*value,axis=1)[:,None]
            out[mode]=-1j*k/(4*np.pi*s.density*speed**2)*value
        return out

    def radiated_power(self,directions,solid_angle_weights):
        """Independent far-field energy integral (W for physical SI opening)."""
        fields=self.far_field(directions);weights=np.asarray(solid_angle_weights,float)
        if weights.shape!=(len(directions),) or not np.isfinite(weights).all() or np.any(weights<0):
            raise ValueError('Nonnegative finite solid angle weights required')
        s=self.crack.solid;omega=2*np.pi*self.crack.frequency_hz
        return float(.5*s.density*omega**2*sum(speed*np.sum(weights*np.sum(abs(fields[mode])**2,axis=1)) for mode,speed in (('L',s.longitudinal),('T',s.shear))))


def prepare(solid,length_mm,width_mm,frequency_hz,orders=(8,8),tail=80.,quadrature_scale=1.,retain_matrix=True):
    """Assemble finite-surface elastic equation by branch-resolved quadrature.

    tail is q_max * min(half_length,half_width). Static separable |qx|, |qy|
    terms are integrated analytically, leaving faster-decaying spectral tails.
    Resource guards are computational limits, not accuracy guarantees.
    """
    if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>0 for v in (length_mm,width_mm,frequency_hz,tail,quadrature_scale)):
        raise ValueError('Positive finite geometry, frequency and quadrature controls required')
    if not isinstance(orders,tuple) or len(orders)!=2 or not all(isinstance(n,int) and not isinstance(n,bool) and 2<=n<=48 for n in orders):
        raise ValueError('Two basis orders in [2,48] required')
    if tail<20 or quadrature_scale<.5:raise ValueError('Insufficient integration controls')
    a=length_mm*.0005;b=width_mm*.0005;omega=2*np.pi*frequency_hz;k=omega/solid.shear
    mu=solid.density*solid.shear**2;xi=solid.shear/solid.longitudinal
    q,weights=_quadrature(solid,a,b,frequency_hz,tail,quadrature_scale)
    count=math.prod(orders)
    chunk_size=min(8192,max(1,12_000_000//count))
    if count*count*len(q)>220_000_000_000:
        raise ValueError('Requested spectral basis exceeds research resource budget')
    ix,iy=np.indices(orders);ix=ix.ravel();iy=iy.ravel();degree=ix+iy
    phase=(1j)**degree[:,None]*(-1j)**degree[None,:]
    masses=[];derivatives=[]
    for n,half in zip(orders,(a,b)):
        z,w=_interval(2*n+4,-1,1);u=np.array([eval_chebyu(i,z) for i in range(n)])
        masses.append(half*(u*(w*(1-z*z)))@u.T)
        derivatives.append(np.diag(np.pi*(np.arange(n)+1)/2))
    dx=np.kron(derivatives[0],masses[1]);dy=np.kron(masses[0],derivatives[1])
    blocks=[-mu*((1-xi*xi)*dx+.5*dy),-mu*(.5*dx+(1-xi*xi)*dy),-mu*(1-xi*xi)*(dx+dy),np.zeros_like(dx)]
    blocks=[m.astype(complex) for m in blocks]
    groups=[np.flatnonzero((ix%2==px)&(iy%2==py)) for px in (0,1) for py in (0,1)]
    # Reflection parity splits matrix assembly into four smaller blocks.
    # Chunking bounds transient transform storage without changing quadrature.
    for start in range(0,len(q),chunk_size):
        part=q[start:start+chunk_size];qw=weights[start:start+chunk_size]
        values=(_transforms(orders,part,a,b)/((-1j)**degree[:,None])).real
        t=symbol(solid,frequency_hz,part);qx,qy=part.T
        corrections=(t[:,0,0]+mu*((1-xi*xi)*qx+.5*qy),t[:,1,1]+mu*(.5*qx+(1-xi*xi)*qy),t[:,2,2]+mu*(1-xi*xi)*(qx+qy),t[:,0,1])
        for j in range(4):
            for group_index,rows in enumerate(groups):
                columns=rows if j<3 else groups[3-group_index]
                if j==3 and group_index>=2:continue
                index=np.ix_(rows,columns)
                update=4*phase[index]*((values[rows]*(qw*corrections[j]))@values[columns].T)
                blocks[j][index]+=update
                if j==3:blocks[j][np.ix_(columns,rows)]+=update.T
    xx,yy,zz,xy=blocks
    factors=[]
    for group_index,rows in enumerate(groups):
        columns=groups[3-group_index]
        indices=np.r_[rows,count+columns]
        tangent=np.block([[xx[np.ix_(rows,rows)],xy[np.ix_(rows,columns)]],
                          [xy[np.ix_(rows,columns)].T,yy[np.ix_(columns,columns)]]])
        lu,pivots=lu_factor(tangent)
        factors.append((indices,lu,pivots))
        lu,pivots=lu_factor(zz[np.ix_(rows,rows)])
        factors.append((2*count+rows,lu,pivots))
    matrix=None
    if retain_matrix:
        zero=np.zeros_like(xx)
        matrix=np.block([[xx,xy,zero],[xy.T,yy,zero],[zero,zero,zz]])
        matrix.flags.writeable=False
    factors=tuple(factors)
    for entry in factors:
        for value in entry:value.flags.writeable=False
    return Crack(solid,float(length_mm),float(width_mm),float(frequency_hz),orders,float(tail),float(quadrature_scale),matrix,factors)
