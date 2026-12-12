"""Server calculation for the operator's physical-pose/RF transaction."""
import math
import hashlib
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
from acoustics.wedge_crack_port import prepare as prepare_field,transfer,MODEL
from acoustics.crack_operator_cache import get_or_prepare
from acoustics.crack_broadband_3d import synthesize


def _cache_number(value):
    value=float(value)
    return int(value) if value.is_integer() else value


def _calculate(request,configuration,progress=None):
    start=perf_counter();data=request['input'];pose=data['pose'];geometry=data['geometry'];flaw=data['flaw'];probe=data['mwb']
    if flaw.get('diameter_mm') is not None:raise ValueError('Indication plane requise / Planar indication required')
    radius=number(geometry['main_OD_mm'],'diameter')/2;wall=number(geometry['main_thickness_mm'],'wall')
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
    fa=math.radians(number(flaw['azimuth_deg'],'flaw azimuth'));depth=number(flaw['depth_mm'],'flaw depth')
    center=np.array([(radius-depth)*np.cos(fa),(radius-depth)*np.sin(fa),number(flaw['z_mm'],'flaw Z')])
    n,u=frame(flaw['azimuth_deg'],number(flaw.get('orientation_deg',0),'flaw orientation'),number(flaw.get('normal_tilt_deg',45),'flaw tilt'),number(flaw.get('roll_deg',0),'flaw roll'))
    length=number(flaw['length_mm'],'flaw length');width=number(flaw['width_mm'],'flaw width')
    maximum_orders=tuple(2*math.ceil((2*np.pi*(frequency*1.25)/steel.shear*size*.0005+extra)/2) for size,extra in ((length,15),(width,17)))
    if max(maximum_orders)>48:raise ValueError('Cas trop grand pour le mode 3D actuel / Case exceeds current 3D solver size')
    if progress:progress(0,1,'Trajets dans le sabot et la pièce / Wedge and specimen rays')
    field=prepare_field(steel,wedge,length,width,center,n,u,[source],[polarization],[1.],counts=(48,36),contact_geometry='cylinder',outer_radius_mm=radius,thickness_mm=wall)
    sigma=frequency*.25/2.355;margin=3/(2*np.pi*sigma)*1e6
    low=float(field.term_delays_s.min()*2e6-margin);high=float(field.term_delays_s.max()*2e6+margin)
    span=high-low;bandwidth=frequency*.5
    required=max(32,math.ceil(2*bandwidth*span*1e-6)+1)
    count=2**math.ceil(math.log2(required))+1
    if count>129:raise ValueError('Pose hors domaine temporel du mode direct actuel / Pose outside current direct-mode time domain')
    frequencies=np.linspace(frequency*.75,frequency*1.25,count);values=[];controls=[]
    for i,f in enumerate(frequencies):
        orders=tuple(2*math.ceil((2*np.pi*f/steel.shear*size*.0005+extra)/2) for size,extra in ((length,15),(width,17)))
        if max(orders)>48:raise ValueError('Cas trop grand pour le mode 3D actuel / Case exceeds current 3D solver size')
        crack,hit=get_or_prepare(steel,_cache_number(length),_cache_number(width),float(f),orders,tail=55)
        result=transfer(crack,field);values.append(result['displacement_per_force_m_N'])
        controls.append(dict(frequency_hz=float(f),orders=list(orders),tail=55,cache_hit=hit))
        if progress:progress(i+1,count,'RF 3D avec sabot / Wedge-coupled 3D RF')
    time=np.linspace(low,high,math.ceil(span*frequencies[-1]*1e-6*16)+1)
    result=synthesize(frequencies,values,np.exp(-.5*((frequencies-frequency)/sigma)**2),time)
    result.update(model=MODEL,operator_connected=True,calibration_applied=False,
                  scope='SINGLE_TRANSMISSION_RAY_WEDGE_FIELD_HOMOGENEOUS_FINITE_CRACK_NO_INTERFACE_SELF_INTERACTION_NO_WALL_RETURNS',
                  pose=dict(pose),indication=dict(flaw),configuration=dict(configuration),geometry=dict(geometry),probe=dict(probe),
                  source_positions_mm=[source.tolist()],force_polarizations=[polarization.tolist()],frequency_controls=controls,
                  position_reference='PROBE_ACOUSTIC_ENTRY_ON_PIPE_OUTER_SURFACE',
                  source='LONGITUDINAL_COMPONENT_OF_INTERNAL_FORCE_IN_WEDGE',
                  evaluation_seconds=perf_counter()-start,
                  runtime=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,architecture=platform.machine(),blas=[dict(api=p['internal_api'],threads=p['num_threads'],version=p.get('version')) for p in threadpool_info()],
                               code_revision=hashlib.sha256(b''.join(p.read_bytes() for p in [Path(__file__)]+sorted((Path(__file__).parent/'acoustics').glob('*.py')))).hexdigest()))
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
