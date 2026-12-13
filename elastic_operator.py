"""Server calculation for the operator's physical-pose/RF transaction."""
import math
import hashlib
import json
import platform
from pathlib import Path
import scipy
import threading
from threadpoolctl import threadpool_limits,threadpool_info

_CALCULATION_LOCK=threading.RLock()
from time import perf_counter
import numpy as np
from acoustics.elastic_interface import Solid
from acoustics.dossier_crack import frame,number
from acoustics.wedge_paths import incident_angle_deg
from acoustics.source_aperture import rectangular_aperture
from acoustics.wedge_crack_port import prepare as prepare_field,transfer,MODEL
from acoustics.crack_operator_cache import get_or_prepare
from acoustics.crack_broadband_3d import synthesize
from acoustics.wedge_wall_crack_port import prepare as prepare_wall,transfer as wall_transfer,MODEL as WALL_MODEL,SCOPE as WALL_SCOPE
from tube_access import frame as tube_frame,to_local,to_world,pose_geometry,branch_access

SOURCE_REVISION_AT_IMPORT=hashlib.sha256(b''.join(p.read_bytes() for p in [Path(__file__)]+sorted((Path(__file__).parent/'acoustics').glob('*.py'))+[Path(__file__).with_name(name) for name in ('tube_access.py','nozzle_domain.py','coverage_geometry.py')])).hexdigest()


def _cache_number(value):
    value=float(value)
    return int(value) if value.is_integer() else value


def _calculate(request,configuration,progress=None):
    frozen=json.loads(request['fingerprint'])
    if frozen.get('configuration')!=configuration or frozen.get('input')!=request['input']:
        raise ValueError('Configuration modifiée : nouveau calcul requis / Configuration changed: request a new calculation')
    if request['input'].get('purpose')=='elastic_sdh_calibration':
        from acoustics.operator_calibration import build
        return dict(request_id=request['request_id'],fingerprint=request['fingerprint'],rf=build(request['input'],configuration,SOURCE_REVISION_AT_IMPORT,progress))
    start=perf_counter();data=request['input'];pose=data['pose'];geometry=data['geometry'];flaw=data['flaw'];probe=data['mwb']
    if flaw.get('diameter_mm') is not None:raise ValueError('Indication plane requise / Planar indication required')
    access_surface=data.get('access_surface','MAIN');access=tube_frame(geometry,access_surface)
    radius=access['radius_mm'];wall=access['thickness_mm']
    density=number(configuration['steel_density'],'steel density');vl=number(configuration['steel_longitudinal'],'steel VL')
    steel=Solid(*map(_cache_number,(density,vl,number(data['material']['VT_m_s'],'steel VT'))))
    wedge=Solid(*[number(configuration[k],k) for k in ('wedge_density','wedge_longitudinal','wedge_shear')])
    az,z,heading=[number(pose[k],k) for k in ('azimuth_deg','z_mm','heading_deg')]
    for value,lo,hi in ((az,data['scan_plan']['azimuth_start_deg'],data['scan_plan']['azimuth_end_deg']),(z,data['scan_plan']['z_start_mm'],data['scan_plan']['z_end_mm'])):
        if not min(lo,hi)<=value<=max(lo,hi):raise ValueError('Pose hors plan / Pose outside scan plan')
    frequency=number(probe['frequency_MHz'],'frequency')*1e6
    if not 1e6<=frequency<=5e6:raise ValueError('Mode 3D actuel : fréquence centrale 1–5 MHz / Current 3D mode: centre frequency 1–5 MHz')
    angle=number(probe['refracted_angle_deg'],'angle');alpha=math.radians(incident_angle_deg(angle,wedge.longitudinal,steel.shear))
    a,h=np.radians([az,heading]);radial=np.array([np.cos(a),np.sin(a),0.]);circ=np.array([-radial[1],radial[0],0.])
    along=np.cos(h)*np.array([0.,0.,1.])+np.sin(h)*circ
    height=number(configuration['wedge_source_height'],'wedge source height')
    # Operator pose denotes acoustic entry at the OD, not the transducer centre.
    source=(radius+height)*radial+np.array([0.,0.,z])-height*np.tan(alpha)*along
    polarization=-np.cos(alpha)*radial+np.sin(alpha)*along
    aperture=configuration.get('source_aperture','POINT')
    if aperture=='POINT':
        sources,polarizations,force_weights=np.array([source]),np.array([polarization]),np.array([1.])
    elif aperture=='RECTANGULAR':
        sources,polarizations,force_weights=rectangular_aperture(
            source,polarization,np.cross(polarization,along)/np.linalg.norm(np.cross(polarization,along)),
            number(configuration['aperture_width_mm'],'aperture width'),
            number(configuration['aperture_height_mm'],'aperture height'),
            configuration.get('aperture_order',5))
    else:raise ValueError('Unknown mechanical source aperture')
    fa=math.radians(number(flaw['azimuth_deg'],'flaw azimuth'));depth=number(flaw['depth_mm'],'flaw depth')
    indication_radius=number(geometry['main_OD_mm'],'main diameter')/2-depth
    center=np.array([indication_radius*np.cos(fa),indication_radius*np.sin(fa),number(flaw['z_mm'],'flaw Z')])
    n,u=frame(flaw['azimuth_deg'],number(flaw.get('orientation_deg',0),'flaw orientation'),number(flaw.get('normal_tilt_deg',45),'flaw tilt'),number(flaw.get('roll_deg',0),'flaw roll'))
    length=number(flaw['length_mm'],'flaw length');width=number(flaw['width_mm'],'flaw width')
    ray_visibility=None
    if access_surface=='BRANCH':
        if not data.get('joint_profiles',{}).get('meshes'):raise ValueError('Surfaces de la même soudure requises pour le second accès / Shared weld surfaces required for branch access')
        from nozzle_domain import Domain
        specimen=dict(geometry=geometry,joint_profiles=data['joint_profiles'])
        domain=Domain(specimen)
        corners=center+np.array([sx*length*.5*u+sy*width*.5*np.cross(n,u) for sx in (-1,1) for sy in (-1,1)])
        if not all(domain.contains(p) for p in corners):raise ValueError('Indication hors matière déclarée / Flaw outside declared material')
        specimen.update(scan_plan={**data['scan_plan'],'access_bounds':{'BRANCH':data['scan_plan']}},mwb=probe,scan_zones=data.get('scan_zones',[]))
        contact_status=branch_access(specimen,dict(**pose,points_mm=[]))
        if contact_status!='NINE_POINT_FOOTPRINT_CHECK_PASSED':raise ValueError('Accès second tube refusé / Branch access rejected: '+contact_status)
        center=to_local(center,access);n=n@access['rotation'];u=u@access['rotation']
        ray_visibility=domain.local_path_valid
    maximum_orders=tuple(2*math.ceil((2*np.pi*(frequency*1.25)/steel.shear*size*.0005+extra)/2) for size,extra in ((length,15),(width,17)))
    if max(maximum_orders)>48:raise ValueError('Cas trop grand pour le mode 3D actuel / Case exceeds current 3D solver size')
    if progress:progress(0,1,'Trajets dans le sabot et la pièce / Wedge and specimen rays')
    field=prepare_field(steel,wedge,length,width,center,n,u,sources,polarizations,force_weights,counts=(48,36),contact_geometry='cylinder',outer_radius_mm=radius,thickness_mm=wall,ray_visibility=ray_visibility,allow_missing_direct=access_surface=='BRANCH')
    include_wall=configuration.get('inner_wall_reflection',False)
    if not isinstance(include_wall,bool):raise ValueError('Boolean inner-wall reflection selection required')
    wall_field=None
    if include_wall:
        if progress:progress(0,1,'Entrées et réflexions couplées / Coupled entry and reflection paths')
        wall_field=prepare_wall(field,reflection_count=configuration.get('wall_reflection_count',1),ray_visibility=ray_visibility)
    sigma=frequency*.25/2.355;margin=3/(2*np.pi*sigma)*1e6
    delays=field.term_delays_s if wall_field is None else np.r_[field.term_delays_s,wall_field.reflected.term_delays_s]
    if not len(delays):raise ValueError('Aucun trajet géométrique admissible depuis cet accès ; diffraction de jonction non calculée / No admissible geometric path from this access; junction diffraction is not calculated')
    low=float(delays.min()*2e6-margin);high=float(delays.max()*2e6+margin)
    span=high-low;bandwidth=frequency*.5
    required=max(32,math.ceil(2*bandwidth*span*1e-6)+1)
    count=2**math.ceil(math.log2(required))+1
    maximum_count=513 if include_wall and configuration.get('wall_reflection_count',1)==3 else 129
    if count>maximum_count:raise ValueError('Pose hors domaine temporel du mode 3D actuel / Pose outside current 3D-mode time domain')
    frequencies=np.linspace(frequency*.75,frequency*1.25,count);values=[];controls=[];families={k:[] for k in ('DD','DR','RD','RR')} if include_wall else {}
    for i,f in enumerate(frequencies):
        orders=tuple(2*math.ceil((2*np.pi*f/steel.shear*size*.0005+extra)/2) for size,extra in ((length,15),(width,17)))
        if max(orders)>48:raise ValueError('Cas trop grand pour le mode 3D actuel / Case exceeds current 3D solver size')
        crack,hit=get_or_prepare(steel,_cache_number(length),_cache_number(width),float(f),orders,tail=55)
        result=transfer(crack,field) if wall_field is None else wall_transfer(crack,wall_field)
        values.append(result['displacement_per_force_m_N'])
        for name in families:families[name].append(result['components'][name])
        controls.append(dict(frequency_hz=float(f),orders=list(orders),tail=55,cache_hit=hit))
        if progress:progress(i+1,count,'RF 3D avec sabot / Wedge-coupled 3D RF')
    time=np.linspace(low,high,math.ceil(span*frequencies[-1]*1e-6*16)+1)
    result=synthesize(frequencies,values,np.exp(-.5*((frequencies-frequency)/sigma)**2),time)
    if include_wall:
        result['components_rf']={}
        for name,value in families.items():
            part=synthesize(frequencies,value,np.exp(-.5*((frequencies-frequency)/sigma)**2),time)
            result['components_rf'][name]={key:part[key] for key in ('rf_displacement_m','analytic_imag_displacement_m','envelope_displacement_m','transfer_real_m_N','transfer_imag_m_N')}
        result['wall_path_statistics']=dict(wall_field.statistics)
    if access_surface=='BRANCH':
        from acoustics.wedge_multireflection import solve_paths_batch as central_reflected_paths
        from acoustics.wedge_paths import cylinder_paths as central_direct_paths
        result['central_paths']=[]
        source_centre=np.average(sources,axis=0,weights=force_weights)
        for mode in ('P','T'):
            if include_wall:
                paths=central_reflected_paths(steel,wedge,source_centre,[center],[mode]*(configuration.get('wall_reflection_count',1)+1),outer_radius_mm=radius,thickness_mm=wall,visibility=ray_visibility)[0]
            else:
                paths=central_direct_paths(steel,source_centre,center,wedge.longitudinal,mode,outer_radius_mm=radius,thickness_mm=wall,visibility=ray_visibility)
            for path in paths:
                local_points=path.get('points_mm',[path.get('source_mm'),path.get('entry_mm'),path.get('target_mm')])
                result['central_paths'].append(dict(modes=path['modes'],time_us=path['time_us'],local_points_mm=local_points,world_points_mm=to_world(local_points,access).tolist(),scope='ADMISSIBLE_CENTRAL_RAY_NOT_FINITE_APERTURE_FIELD_MAP'))
        result['joint_profiles']=data['joint_profiles']
        result['ray_background']=dict(access_surface='BRANCH',material_visibility='FINITE_MAIN_AND_BRANCH_ANNULI_WITH_BORE_OPENING_AND_DECLARED_WELD_LOFT',direct_ray_terms=len(field.term_nodes),reflected_ray_terms=len(wall_field.reflected.term_nodes) if wall_field else 0,junction_scattering_included=False)
    result.update(model=wall_field.statistics.get('model',WALL_MODEL) if include_wall else MODEL,operator_connected=True,calibration_applied=False,
                  scope=wall_field.statistics.get('scope',WALL_SCOPE) if include_wall else 'SINGLE_TRANSMISSION_RAY_WEDGE_FIELD_HOMOGENEOUS_FINITE_CRACK_NO_INTERFACE_SELF_INTERACTION_NO_WALL_RETURNS',
                  pose=dict(pose),indication=dict(flaw),configuration=dict(configuration),geometry=dict(geometry),probe=dict(probe),
                  material=dict(name=data['material'].get('name'),density_kg_m3=steel.density,longitudinal_m_s=steel.longitudinal,shear_m_s=steel.shear),
                  source_positions_mm=to_world(sources,access).tolist(),force_polarizations=(polarizations@access['rotation'].T).tolist(),force_weights=force_weights.tolist(),frequency_controls=controls,
                  access_surface=access_surface,probe_pose_world={k:v.tolist() for k,v in pose_geometry(geometry,pose,access_surface).items() if k!='access'},
                  calculation_frame=dict(origin_mm=access['origin'].tolist(),rotation_local_to_world=access['rotation'].tolist(),radius_mm=radius,thickness_mm=wall),
                  local_source_positions_mm=sources.tolist(),local_indication_center_mm=center.tolist(),
                  aperture_metadata=dict(kind=aperture,quadrature_points=len(sources),total_force_N=1.,model='COHERENT_INTERNAL_LONGITUDINAL_FORCE_APERTURE_NOT_PIEZOELECTRIC_PISTON'),
                  position_reference='PROBE_ACOUSTIC_ENTRY_ON_PIPE_OUTER_SURFACE',
                  source='LONGITUDINAL_COMPONENT_OF_INTERNAL_FORCE_IN_WEDGE',
                  evaluation_seconds=perf_counter()-start,
                  runtime=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,architecture=platform.machine(),blas=[dict(api=p['internal_api'],threads=p['num_threads'],version=p.get('version')) for p in threadpool_info()],
                               code_revision=SOURCE_REVISION_AT_IMPORT))
    return dict(request_id=request['request_id'],fingerprint=request['fingerprint'],rf=result)



def calculate(request,configuration,progress=None):
    queued=perf_counter()
    # Avoid oversubscribing a limited host with two competing BLAS pools.
    # Queue time is separate from acoustic time and from pure calculation time.
    with _CALCULATION_LOCK:
        queue_seconds=perf_counter()-queued
        with threadpool_limits(limits=1):
            response=_calculate(request,configuration,progress)
        response['rf']['server_queue_seconds']=queue_seconds
        return response
