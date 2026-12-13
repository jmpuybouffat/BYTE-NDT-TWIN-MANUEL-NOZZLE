"""Finite-crack response with direct and once-reflected wedge illumination.

This composes actual vector ray loads with the existing finite 3D crack solve.
It is a first-reflection background-field approximation, NOT the Green function
of the entire nozzle. In particular it excludes the bare backwall echo, repeated
wall/crack self-interaction, junction scattering and surface/creeping waves.
"""
from dataclasses import dataclass,replace
from itertools import product
import numpy as np
from .wedge_reflected_paths import solve_paths,transmitted_reflected_green
from .wedge_reflected_paths_batch import solve_paths_batch
from .wedge_multireflection import solve_paths_batch as solve_multiple,green as multiple_green
from .elastic_crack import traction_per_omega

MODEL='FINITE_3D_CRACK_WEDGE_DIRECT_PLUS_ONE_INNER_REFLECTION_PER_LEG_V1'
SCOPE='RAY_BACKGROUND_ONE_INNER_REFLECTION_PER_CRACK_LEG_NO_BARE_WALL_ECHO_NO_INTERFACE_SELF_INTERACTION_NO_JUNCTION'


@dataclass(frozen=True)
class WallIllumination:
    direct: object
    reflected: object
    statistics: object


def prepare(direct,*,thickness_mm=None,batched_paths=True,reflection_count=1,ray_visibility=None):
    """Prepare one inner-wall reflection in each illuminating P/T branch.

    The direct Illumination supplies the immutable crack quadrature, aperture
    and materials. Joint Fermat entry/reflection points are solved per node and
    mode pair. No direct-ray entry is reused as a guessed reflection entry.
    """
    if type(reflection_count) is not int or reflection_count not in (1,3):raise ValueError('One or three reflections per selected crack leg required')
    if reflection_count==3 or ray_visibility is not None:return _prepare_multiple(direct,thickness_mm,reflection_count,ray_visibility)
    if direct.contact_geometry not in ('plane','cylinder'):raise ValueError('Plane/cylinder illumination required')
    parameters=direct.contact_parameters
    if direct.contact_geometry=='plane' and thickness_mm is None:
        raise ValueError('An explicit slab thickness is required for a plane wall')
    if direct.contact_geometry=='cylinder' and thickness_mm is not None and thickness_mm!=parameters['thickness_mm']:
        raise ValueError('Reflected and direct cylinder wall thickness must agree')
    outer=parameters.get('outer_radius_mm',200.);thickness=parameters.get('thickness_mm',thickness_mm)
    if not np.isfinite(thickness) or thickness<=0:raise ValueError('Positive finite wall thickness required')
    xx,yy=np.meshgrid(direct.quadrature_x,direct.quadrature_y,indexing='ij')
    local=np.stack((xx.ravel()*direct.length_mm/2,yy.ravel()*direct.width_mm/2,np.zeros(xx.size)),axis=-1)
    points=direct.center_mm+local@direct.frame.T
    if direct.contact_geometry=='plane':
        corners=direct.center_mm+np.array([[sx*direct.length_mm/2,sy*direct.width_mm/2,0] for sx in (-1,1) for sy in (-1,1)])@direct.frame.T
        if np.any(np.r_[points[:,2],corners[:,2]]>=thickness):raise ValueError('Complete crack must lie inside the slab')
    nodes=[];modes=[];coefficients=[];travel=[];minimum=[];frequency=4e6
    counts={a+b:0 for a in ('P','T') for b in ('P','T')};missing=dict.fromkeys(counts,0)
    bundles={}
    if direct.contact_geometry=='cylinder' and batched_paths:
        for source_index,(source,weight) in enumerate(zip(direct.sources_mm,direct.force_weights)):
            if weight==0:continue
            for mi in ('P','T'):
                for mo in ('P','T'):
                    bundles[source_index,mi,mo]=solve_paths_batch(direct.steel,direct.wedge,source,points,mi,mo,outer_radius_mm=outer,thickness_mm=thickness)
    for node,target in enumerate(points):
        for source_index,(source,pol,weight,emission) in enumerate(zip(direct.sources_mm,direct.polarizations,direct.force_weights,direct.excitation_delays_us)):
            if weight==0:continue
            for mi in ('P','T'):
                for mode_index,mo in enumerate(('P','T')):
                    paths=(bundles[source_index,mi,mo][node] if bundles else solve_paths(direct.steel,direct.wedge,source,target,mi,mo,geometry=direct.contact_geometry,outer_radius_mm=outer,thickness_mm=thickness))
                    if not paths:missing[mi+mo]+=1
                    for path in paths:
                        field=transmitted_reflected_green(direct.wedge,direct.steel,path,frequency)
                        vector=(field['displacement_per_force_m_N']@pol)*weight*np.exp(-2j*np.pi*frequency*path['time_us']*1e-6)
                        traction=traction_per_omega(direct.steel,path['directions'][-1],vector,direct.frame[:,2],mo)@direct.frame
                        coefficients.append(traction);nodes.append(node);modes.append(mode_index)
                        travel.append((path['time_us']+emission)*1e-6);counts[mi+mo]+=1
                        minimum.append(field['minimum_leg_wavelengths']/frequency)
    if not nodes:raise ValueError('No isolated admissible reflected ray; diffraction/caustic model may be required')
    arrays=[np.array(nodes),np.array(modes),np.array(coefficients),np.array(travel)]
    for value in arrays:value.flags.writeable=False
    reflected=replace(direct,term_nodes=arrays[0],term_modes=arrays[1],term_traction_per_omega=arrays[2],term_delays_s=arrays[3],minimum_leg_time_s=min(minimum))
    statistics=dict(reflected_rays_by_mode=counts,missing_geometrical_branches_by_mode=missing,
                    reflections_per_reflected_leg=1,model=MODEL,scope=SCOPE,
                    node_count=len(points),minimum_leg_time_s=float(min(minimum)),
                    earliest_one_way_us=float(min(travel)*1e6),latest_one_way_us=float(max(travel)*1e6),
                    search_exhaustive=False,bare_backwall_echo_included=False)
    return WallIllumination(direct,reflected,statistics)


def _prepare_multiple(direct,thickness_mm,reflection_count=3,ray_visibility=None):
    """Direct plus selected three-reflection family, not a full wall series.

    All 16 P/T mode sequences are retained on the four steel legs. R denotes
    three reflections in this family; intermediate one/two-reflection families
    are not silently included or claimed.
    """
    if direct.contact_geometry not in ('plane','cylinder'):raise ValueError('Plane/cylinder illumination required')
    parameters=direct.contact_parameters;outer=parameters.get('outer_radius_mm',200.)
    if direct.contact_geometry=='plane' and thickness_mm is None:raise ValueError('Explicit slab thickness required')
    thickness=parameters.get('thickness_mm',thickness_mm)
    if thickness_mm is not None and thickness!=thickness_mm:raise ValueError('Direct and reflected wall dimensions disagree')
    xx,yy=np.meshgrid(direct.quadrature_x,direct.quadrature_y,indexing='ij')
    local=np.stack((xx.ravel()*direct.length_mm/2,yy.ravel()*direct.width_mm/2,np.zeros(xx.size)),axis=-1)
    points=direct.center_mm+local@direct.frame.T
    corners=direct.center_mm+np.array([[sx*direct.length_mm/2,sy*direct.width_mm/2,0] for sx in (-1,1) for sy in (-1,1)])@direct.frame.T
    if direct.contact_geometry=='plane' and np.any(np.r_[points[:,2],corners[:,2]]>=thickness):raise ValueError('Complete crack must lie inside slab')
    nodes=[];modes=[];coefficients=[];travel=[];minimum=[];frequency=4e6
    counts={''.join(m):0 for m in product(('P','T'),repeat=reflection_count+1)};missing=dict.fromkeys(counts,0)
    for source,pol,weight,emission in zip(direct.sources_mm,direct.polarizations,direct.force_weights,direct.excitation_delays_us):
        if weight==0:continue
        for sequence in product(('P','T'),repeat=reflection_count+1):
            key=''.join(sequence)
            bundle=solve_multiple(direct.steel,direct.wedge,source,points,sequence,geometry=direct.contact_geometry,outer_radius_mm=outer,thickness_mm=thickness,visibility=ray_visibility)
            for node,paths in enumerate(bundle):
                if not paths:missing[key]+=1
                for path in paths:
                    field=multiple_green(direct.wedge,direct.steel,path,frequency)
                    vector=(field['displacement_per_force_m_N']@pol)*weight*np.exp(-2j*np.pi*frequency*path['time_us']*1e-6)
                    traction=traction_per_omega(direct.steel,path['directions'][-1],vector,direct.frame[:,2],sequence[-1])@direct.frame
                    nodes.append(node);modes.append(0 if sequence[-1]=='P' else 1);coefficients.append(traction)
                    travel.append((path['time_us']+emission)*1e-6);counts[key]+=1;minimum.append(field['minimum_leg_wavelengths']/frequency)
    if not nodes:raise ValueError('No isolated admissible three-reflection ray; uniform/diffracted field may be required')
    arrays=[np.array(nodes),np.array(modes),np.array(coefficients),np.array(travel)]
    for array in arrays:array.flags.writeable=False
    reflected=replace(direct,term_nodes=arrays[0],term_modes=arrays[1],term_traction_per_omega=arrays[2],term_delays_s=arrays[3],minimum_leg_time_s=min(minimum))
    statistics=dict(reflected_rays_by_mode=counts,missing_geometrical_branches_by_mode=missing,node_count=len(points),
        reflections_per_reflected_leg=reflection_count,omitted_reflection_counts=[1,2] if reflection_count==3 else [],search_exhaustive=False,bare_backwall_echo_included=False,
        earliest_one_way_us=float(min(travel)*1e6),latest_one_way_us=float(max(travel)*1e6),minimum_leg_time_s=float(min(minimum)),
        model='FINITE_3D_CRACK_WEDGE_DIRECT_PLUS_THREE_WALL_REFLECTIONS_PER_LEG_V1' if reflection_count==3 else MODEL,
        scope=f'SELECTED_DIRECT_AND_{reflection_count}_REFLECTION_FAMILY_NO_OTHER_FAMILIES_NO_JUNCTION_SCATTERING_NO_BARE_WALL_ECHO')
    return WallIllumination(direct,reflected,statistics)


def transfer(crack,transmit,receive=None):
    """Coherent DD, DR, RD and RR response, including reciprocal reception.

    D = direct crack leg; R = one inner-wall reflection on that crack leg.
    DR and RD must be added as complex amplitudes, not as energy fractions.
    """
    receive=transmit if receive is None else receive
    if transmit.statistics.get('reflections_per_reflected_leg',1)!=receive.statistics.get('reflections_per_reflected_leg',1):raise ValueError('Transmit/receive reflected family must agree')
    for field in (transmit.direct,transmit.reflected,receive.direct,receive.reflected):
        if not np.allclose(field.center_mm,transmit.direct.center_mm,rtol=0,atol=1e-12) or not np.allclose(field.frame,transmit.direct.frame,rtol=0,atol=1e-12):raise ValueError('All legs must use the same physical crack frame')
    tx=[f.loads(crack).sum(axis=0) for f in (transmit.direct,transmit.reflected)]
    rx=[f.loads(crack).sum(axis=0) for f in (receive.direct,receive.reflected)]
    parts={}
    for i,a in enumerate(('D','R')):
        opening=crack.solve_load(tx[i]).coefficients
        for j,b in enumerate(('D','R')):parts[a+b]=complex(-np.sum(rx[j]*opening))
    return dict(model=transmit.statistics.get('model',MODEL),displacement_per_force_m_N=sum(parts.values()),components=parts,
                calibration_applied=False,operator_connected=False,scope=transmit.statistics.get('scope',SCOPE),
                minimum_leg_wavelengths=min(f.minimum_leg_time_s for f in (transmit.direct,transmit.reflected,receive.direct,receive.reflected))*crack.frequency_hz)
