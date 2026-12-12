"""Monostatic same-mode SDH reference coupled to the crack engine's wedge Green.

Exact infinite-cylinder same-mode backscatter per length; factorized incident
beam approximation as in the SDH measurement model: beam variation over the
hole cross-section is neglected, axial variation is integrated coherently.
This is not exact 3D finite-hole scattering: end caps, axial-obliquity coupling,
multiple scattering and cross-mode bistatic response are absent. One selected
P/P or SV/SV direct reference only, not a complete calibration or total echo.

All propagation legs use the same local-bonded high-frequency Green as the
finite-crack port. SI compliance m/N; geometry mm. Source weights sum to one.
"""
from dataclasses import dataclass
import math
import numpy as np
from numpy.polynomial.legendre import leggauss
from .wedge_paths import planar_path,cylinder_paths,transmitted_green
from .cavity_cylinder import modal_solution,pulse_echo_per_length

MODEL='WEDGE_SDH_ELASTIC_CYLINDER_FACTORIZED_SAME_MODE_PORT_V1'


def _unit(value):
    value=np.asarray(value,float)
    if value.shape!=(3,) or not np.isfinite(value).all() or not np.isclose(value@value,1,rtol=0,atol=1e-10):
        raise ValueError('Finite unit axis required')
    return value


@dataclass(frozen=True)
class SDHField:
    steel: object
    radius_mm: float
    mode: str
    axial_weights_m: object
    term_nodes: object
    geometric_displacement_per_force: object
    delays_s: object
    central_one_way_time_us: float
    central_steel_path_mm: float
    metadata: object

    def evaluate(self,frequency_hz):
        if not math.isfinite(frequency_hz) or frequency_hz<=0:
            raise ValueError('Positive finite frequency required')
        field=np.zeros(len(self.axial_weights_m),complex)
        np.add.at(field,self.term_nodes,self.geometric_displacement_per_force*np.exp(2j*np.pi*frequency_hz*self.delays_s))
        amplitude=pulse_echo_per_length(modal_solution(self.steel,self.radius_mm,frequency_hz,'P' if self.mode=='P' else 'SV'))
        speed=self.steel.longitudinal if self.mode=='P' else self.steel.shear
        # Outgoing cylindrical P/SV backscatter bases are opposite to the
        # reciprocal incident force polarization: minus sign is necessary.
        integral=np.sum(field*field*self.axial_weights_m)
        compliance=-4*np.pi*self.steel.density*speed**2*amplitude*integral
        return dict(model=MODEL,displacement_per_force_m_N=complex(compliance),
                    scattering_amplitude_per_length=complex(amplitude),
                    beam_squared_integral_m3_per_N2=complex(integral),
                    family='PP_DIRECT' if self.mode=='P' else 'TT_DIRECT',
                    calibration_applied=False,operator_connected=False,
                    assumptions=dict(self.metadata))


def prepare(steel,wedge,center_mm,axis,radius_mm,length_mm,sources_mm,polarizations,weights,
            *,mode='T',nodes=64,contact_geometry='plane',outer_radius_mm=200.,thickness_mm=20.,excitation_delays_us=None):
    center=np.asarray(center_mm,float);axis=_unit(axis)
    sources=np.asarray(sources_mm,float);pols=np.asarray(polarizations,float);weights=np.asarray(weights,float)
    if center.shape!=(3,) or not np.isfinite(center).all() or sources.ndim!=2 or sources.shape[1]!=3 or not len(sources) or pols.shape!=sources.shape or weights.shape!=(len(sources),):
        raise ValueError('Consistent finite source arrays and center required')
    if not all(np.isfinite(a).all() for a in (sources,pols,weights)) or np.any(weights<0) or not np.isclose(weights.sum(),1,rtol=0,atol=1e-12) or not np.allclose(np.sum(pols*pols,axis=1),1,rtol=0,atol=1e-10):
        raise ValueError('Unit force polarizations and unit-sum nonnegative weights required')
    if mode not in ('P','T') or not all(math.isfinite(v) and v>0 for v in (radius_mm,length_mm)) or type(nodes) is not int or not 8<=nodes<=512:
        raise ValueError('Selected P/T mode, positive dimensions and 8..512 nodes required')
    delays=np.zeros(len(sources)) if excitation_delays_us is None else np.asarray(excitation_delays_us,float)
    if delays.shape!=weights.shape or not np.isfinite(delays).all() or np.any(delays<0):raise ValueError('Nonnegative source delays required')
    def path(source,target):
        if contact_geometry=='plane':return planar_path(steel,source,target,wedge.longitudinal,mode)
        if contact_geometry!='cylinder':raise ValueError('Plane/cylinder contact required')
        paths=cylinder_paths(steel,source,target,wedge.longitudinal,mode,outer_radius_mm,thickness_mm)
        if len(paths)!=1:raise ValueError('Unique direct reference ray required')
        return paths[0]
    central=path(weights@sources,center);direction=np.asarray(central['directions'][1])
    if abs(axis@direction)>1e-8:raise ValueError('Central ray must be perpendicular to SDH axis')
    polarization=direction if mode=='P' else np.cross(axis,direction)
    x,w=leggauss(nodes);targets=center+x[:,None]*length_mm/2*axis
    ends=center+np.array([-1.,1.])[:,None]*length_mm/2*axis
    if contact_geometry=='plane' and np.min(ends[:,2])-radius_mm*np.sqrt(1-axis[2]**2)<=0:
        raise ValueError('Complete SDH section must remain inside the steel')
    if contact_geometry=='cylinder':
        radii=np.linalg.norm(np.r_[targets,ends][:,:2],axis=1)
        if np.min(radii)-radius_mm<=outer_radius_mm-thickness_mm or np.max(radii)+radius_mm>=outer_radius_mm:
            raise ValueError('Complete SDH section must remain inside the pipe wall')
    term_nodes=[];coeff=[];times=[];angular=[]
    reference_frequency=4e6
    for node,target in enumerate(targets):
        for source,pol,weight,delay in zip(sources,pols,weights,delays):
            if weight==0:continue
            ray=path(source,target)
            green=transmitted_green(wedge,steel,ray,reference_frequency)['displacement_per_force_m_N']
            value=(polarization@green@pol)*weight*np.exp(-2j*np.pi*reference_frequency*ray['time_us']*1e-6)
            term_nodes.append(node);coeff.append(value);times.append(ray['time_us']*1e-6+delay*1e-6)
            angular.append(abs(float(axis@np.asarray(ray['directions'][1]))))
    arrays=[w*length_mm*.0005,np.array(term_nodes),np.array(coeff),np.array(times)]
    for value in arrays:value.flags.writeable=False
    return SDHField(steel,float(radius_mm),mode,*arrays,float(central['time_us']),float(central['lengths_mm'][1]),
                    dict(contact_geometry=contact_geometry,axial_nodes=nodes,integrated_length_mm=float(length_mm),
                         beam_uniform_over_hole_section_assumed=True,finite_end_scattering_included=False,
                         maximum_local_axial_obliquity_deg=float(np.degrees(np.arcsin(max(angular)))),
                         local_axial_obliquity_scattering_correction_included=False,
                         source='LONGITUDINAL_COMPONENT_OF_INTERNAL_FORCE_IN_WEDGE',total_force_N=1.,
                         selected_mode_only=True,instrument_qualification=False))
