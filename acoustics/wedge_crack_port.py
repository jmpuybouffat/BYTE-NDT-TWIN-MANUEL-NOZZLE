"""Wedge-transmitted ray illumination coupled to the finite 3D crack equation.

The wedge field is a high-frequency, single-transmission P -> P/SV field;
its radiative traction neglects amplitude/polarization derivatives. The crack
operator remains the homogeneous full-space operator: reflected crack/interface
self-interaction, wall returns and the nozzle junction are not included.
Perfectly bonded local contact, no fluid film; no device calibration inferred.
"""
from dataclasses import dataclass
import math
import numpy as np
from scipy.special import roots_chebyu,eval_chebyu
from .wedge_paths import planar_path,cylinder_paths,transmitted_green
from .wedge_paths_batch import cylinder_paths_batch
from .elastic_crack import traction_per_omega
from .crack_broadband_3d import synthesize as synthesize_rf

MODEL='FINITE_3D_CRACK_WEDGE_SINGLE_TRANSMISSION_RADIATIVE_PORT_V1'


@dataclass(frozen=True)
class Illumination:
    steel: object
    wedge: object
    length_mm: float
    width_mm: float
    center_mm: object
    frame: object
    counts: tuple
    ab_m2: float
    quadrature_x: object
    quadrature_y: object
    weights_x: object
    weights_y: object
    term_nodes: object
    term_modes: object
    term_traction_per_omega: object
    term_delays_s: object
    minimum_leg_time_s: float
    sources_mm: object
    polarizations: object
    force_weights: object
    excitation_delays_us: object
    contact_geometry: str
    contact_parameters: object

    def loads(self,crack):
        """Return separate transmitted P/SV projected loads, with coherent phase."""
        if (crack.solid,crack.length_mm,crack.width_mm)!=(self.steel,self.length_mm,self.width_mm):
            raise ValueError('Illumination and crack material/size disagree')
        nx,ny=self.counts;omega=2*np.pi*crack.frequency_hz
        traction=np.zeros((2,nx*ny,3),complex)
        terms=1j*omega*self.term_traction_per_omega*np.exp(1j*omega*self.term_delays_s)[:,None]
        np.add.at(traction,(self.term_modes,self.term_nodes),terms)
        traction=traction.reshape(2,nx,ny,3)
        ux=np.array([eval_chebyu(i,self.quadrature_x) for i in range(crack.orders[0])])
        uy=np.array([eval_chebyu(i,self.quadrature_y) for i in range(crack.orders[1])])
        load=-self.ab_m2*np.einsum('mi,nj,sijc,i,j->scmn',ux,uy,traction,self.weights_x,self.weights_y,optimize=True)
        return load.reshape(2,3,math.prod(crack.orders))


def prepare(steel,wedge,length_mm,width_mm,center_mm,normal,length_axis,sources_mm,polarizations,weights,
            *,counts=(24,24),contact_geometry='plane',outer_radius_mm=200.,thickness_mm=20.,excitation_delays_us=None,batched_paths=True,ray_visibility=None,allow_missing_direct=False):
    """Trace the entire crack quadrature once; reuse ray geometry across frequency.

    Plane contact: wedge z<0, steel z>0. Cylinder contact: wedge outside radius,
    target crack inside its steel wall. Separate local normals are used at every
    entry point and at the crack; the nominal steering angle is never substituted.
    Sources represent longitudinal components of internal mechanical point forces
    in the wedge, with coherent aperture weights and optional emission delays.
    """
    center=np.array(center_mm,float,copy=True);n=np.array(normal,float,copy=True);u=np.array(length_axis,float,copy=True)
    if any(v.shape!=(3,) for v in (center,n,u)) or not np.isfinite([center,n,u]).all() or not np.isclose(np.linalg.norm(n),1) or not np.isclose(np.linalg.norm(u),1) or abs(n@u)>1e-10:
        raise ValueError('Finite crack center and orthonormal normal/length axis required')
    if not all(math.isfinite(v) and v>0 for v in (length_mm,width_mm)):
        raise ValueError('Positive finite crack size required')
    if contact_geometry not in ('plane','cylinder') or not isinstance(counts,tuple) or len(counts)!=2 or not all(isinstance(v,int) and 4<=v<=128 for v in counts):
        raise ValueError('Plane/cylinder contact and two quadrature counts in [4,128] required')
    sources=np.array(sources_mm,float,copy=True);pols=np.array(polarizations,float,copy=True);weights=np.array(weights,float,copy=True)
    if sources.ndim!=2 or sources.shape[1]!=3 or not len(sources) or pols.shape!=sources.shape or weights.shape!=(len(sources),) or not all(np.isfinite(v).all() for v in (sources,pols,weights)) or np.any(weights<0) or not np.isclose(weights.sum(),1,rtol=0,atol=1e-12) or not np.allclose(np.linalg.norm(pols,axis=1),1,rtol=0,atol=1e-10):
        raise ValueError('Finite aperture with unit polarizations and nonnegative unit-sum weights required')
    delays=np.zeros(len(sources)) if excitation_delays_us is None else np.array(excitation_delays_us,float,copy=True)
    if delays.shape!=(len(sources),) or not np.isfinite(delays).all() or np.any(delays<0):raise ValueError('Nonnegative finite emission delays required')
    frame=np.column_stack((u,np.cross(n,u),n))
    x,wx=roots_chebyu(counts[0]);y,wy=roots_chebyu(counts[1]);xx,yy=np.meshgrid(x,y,indexing='ij')
    a=length_mm*.0005;b=width_mm*.0005
    local=np.stack((xx.ravel()*a*1000,yy.ravel()*b*1000,np.zeros(xx.size)),axis=-1)
    points=center+local@frame.T
    corners=center+np.array([[sx*a*1000,sy*b*1000,0.] for sx in (-1,1) for sy in (-1,1)])@frame.T
    if contact_geometry=='plane':
        if np.any(sources[:,2]>=0) or np.any(np.r_[points[:,2],corners[:,2]]<=0):raise ValueError('Wedge sources and complete crack must lie on correct sides of plane')
    else:
        if not math.isfinite(outer_radius_mm) or not math.isfinite(thickness_mm) or not 0<thickness_mm<outer_radius_mm:raise ValueError('Invalid pipe dimensions')
        radii=np.linalg.norm(np.r_[points,corners][:,:2],axis=1)
        if np.any(np.linalg.norm(sources[:,:2],axis=1)<=outer_radius_mm) or (ray_visibility is None and np.any(radii>=outer_radius_mm)) or np.any(radii<=outer_radius_mm-thickness_mm):raise ValueError('Wedge sources outside cylinder and crack surface inside steel wall required')
    bundles={}
    if contact_geometry=='cylinder' and batched_paths:
        for source_index,(source,weight) in enumerate(zip(sources,weights)):
            if weight==0:continue
            for mode_index,mode in enumerate(('P','T')):
                bundles[source_index,mode_index]=cylinder_paths_batch(steel,source,points,wedge.longitudinal,mode,outer_radius_mm,thickness_mm,visibility=ray_visibility)
    term_nodes=[];term_modes=[];coefficients=[];travel=[];minimum=[];reference_frequency=4e6
    for node,target in enumerate(points):
        for source_index,(source,pol,weight,emission) in enumerate(zip(sources,pols,weights,delays)):
            if weight==0:continue
            for mode_index,mode in enumerate(('P','T')):
                paths=([planar_path(steel,source,target,wedge.longitudinal,mode=mode)] if contact_geometry=='plane' else
                       (bundles[source_index,mode_index][node] if bundles else cylinder_paths(steel,source,target,wedge.longitudinal,mode=mode,outer_radius_mm=outer_radius_mm,thickness_mm=thickness_mm,visibility=ray_visibility)))
                if not paths and not allow_missing_direct:raise ValueError('Direct transmitted ray missing: bore-shadow/junction diffraction unsupported')
                for path in paths:
                    green=transmitted_green(wedge,steel,path,reference_frequency)
                    geometric=(green['displacement_per_force_m_N']@pol)*weight*np.exp(-2j*np.pi*reference_frequency*path['time_us']*1e-6)
                    traction=traction_per_omega(steel,path['directions'][1],geometric,n,mode)@frame
                    coefficients.append(traction);term_nodes.append(node);term_modes.append(mode_index)
                    travel.append((path['time_us']+emission)*1e-6)
                    minimum.append(min(l*.001/c for l,c in zip(path['lengths_mm'],path['velocities_m_s'])))
    arrays=[center,frame,x,y,wx,wy,np.array(term_nodes,dtype=int),np.array(term_modes,dtype=int),np.array(coefficients,complex).reshape(-1,3),np.array(travel),sources,pols,weights,delays]
    for value in arrays:value.flags.writeable=False
    center,frame,x,y,wx,wy,nodes,modes,coeff,travel,sources,pols,weights,delays=arrays
    return Illumination(steel,wedge,float(length_mm),float(width_mm),center,frame,counts,a*b,x,y,wx,wy,nodes,modes,coeff,travel,min(minimum,default=float('inf')),sources,pols,weights,delays,contact_geometry,dict(outer_radius_mm=float(outer_radius_mm),thickness_mm=float(thickness_mm)) if contact_geometry=='cylinder' else dict(plane_z_mm=0.))


def transfer(crack,transmit,receive=None,components=False):
    """Received mechanical compliance after wedge transmit, crack solve, return.

    Wedge entry and exit are both included by the reciprocal traction product;
    it is not a post-hoc time shift or scalar gain on steel-only RF.
    """
    receive=transmit if receive is None else receive
    if not np.allclose(transmit.center_mm,receive.center_mm,rtol=0,atol=1e-12) or not np.allclose(transmit.frame,receive.frame,rtol=0,atol=1e-12):raise ValueError('Transmit and receive must use the same physical crack frame')
    tx=transmit.loads(crack);rx=receive.loads(crack)
    total=complex(-np.sum(rx.sum(axis=0)*crack.solve_load(tx.sum(axis=0)).coefficients))
    parts={}
    if components:
        for i,a in enumerate(('P','T')):
            opening=crack.solve_load(tx[i]).coefficients
            for j,b in enumerate(('P','T')):parts[a+b]=complex(-np.sum(rx[j]*opening))
    return dict(model=MODEL,displacement_per_force_m_N=total,components=parts,
                minimum_leg_wavelengths=min(transmit.minimum_leg_time_s,receive.minimum_leg_time_s)*crack.frequency_hz,
                calibration_applied=False,operator_connected=False,
                scope='SINGLE_TRANSMISSION_RAY_WEDGE_FIELD_HOMOGENEOUS_FINITE_CRACK_NO_INTERFACE_SELF_INTERACTION_NO_WALL_RETURNS')


def synthesize(cracks,transmit,excitation_density,time_us,receive=None,force_N=1.):
    """Use prepared crack matrices and illumination geometry for broadband RF."""
    cracks=tuple(cracks)
    if not cracks:raise ValueError('Prepared frequency operators required')
    receive=transmit if receive is None else receive
    results=[transfer(c,transmit,receive) for c in cracks]
    output=synthesize_rf([c.frequency_hz for c in cracks],[r['displacement_per_force_m_N'] for r in results],excitation_density,time_us,force_N)
    output.update(model=MODEL,source='LONGITUDINAL_COMPONENT_OF_INTERNAL_FORCE_IN_WEDGE',
                  scope=results[0]['scope'],contact_geometry=transmit.contact_geometry,contact_parameters=dict(transmit.contact_parameters),
                  surface_quadrature=list(transmit.counts),
                  steel=dict(density_kg_m3=transmit.steel.density,longitudinal_m_s=transmit.steel.longitudinal,shear_m_s=transmit.steel.shear),
                  frequency_controls=[dict(frequency_hz=c.frequency_hz,orders=list(c.orders),tail=c.tail,quadrature_scale=c.quadrature_scale) for c in cracks],
                  receive_sources_mm=receive.sources_mm.tolist(),receive_force_polarizations=receive.polarizations.tolist(),
                  receive_force_weights=receive.force_weights.tolist(),receive_excitation_delays_us=receive.excitation_delays_us.tolist(),
                  crack_center_mm=transmit.center_mm.tolist(),crack_frame=transmit.frame.tolist(),
                  length_mm=transmit.length_mm,width_mm=transmit.width_mm,
                  wedge=dict(density_kg_m3=transmit.wedge.density,longitudinal_m_s=transmit.wedge.longitudinal,shear_m_s=transmit.wedge.shear),
                  source_positions_mm=transmit.sources_mm.tolist(),force_polarizations=transmit.polarizations.tolist(),
                  force_weights=transmit.force_weights.tolist(),excitation_delays_us=transmit.excitation_delays_us.tolist(),
                  minimum_leg_wavelengths=min(r['minimum_leg_wavelengths'] for r in results))
    return output
