"""Read-only dossier bridge to the effective-force elastic crack model.
No device calibration, wedge or finite probe aperture is inferred from a dossier.
"""
import copy
import math
import numpy as np
from .elastic_interface import Solid
from .crack_port import prepare, synthesize
from .scattering_domains import assess

MODEL = 'RECIPROCAL_ELASTIC_KIRCHHOFF_OPEN_PLANAR_CRACK_EFFECTIVE_FORCE_PORT_V2'
FIELDS = ('azimuth_deg','z_mm','depth_mm','length_mm','width_mm','orientation_deg','normal_tilt_deg','roll_deg')


def number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('Finite numeric value required: '+name)
    return float(value)


def frame(azimuth, orientation, tilt, roll):
    a,o,t,q=np.radians([azimuth,orientation,tilt,roll])
    radial=np.array([math.cos(a),math.sin(a),0.]);circ=np.array([-radial[1],radial[0],0.])
    forward=np.array([0.,0.,math.cos(o)])+math.sin(o)*circ
    normal=math.cos(t)*radial-math.sin(t)*forward
    u0=np.cross(radial,forward);u0/=np.linalg.norm(u0)
    u=math.cos(q)*u0+math.sin(q)*np.cross(normal,u0)
    return normal,u


def calculate(dossier, indication_id, pose, *, density, longitudinal_speed,
              variant=None, reflections=False):
    """Use explicit L speed and density; existing scalar profiles remain untouched.

    variant is one field/value only; both states use identical pose, excitation,
    material and quadrature. Output uses SI mechanical displacement, no gain.
    """
    data=copy.deepcopy(dossier)
    if str(data.get('acquisition','')).startswith('PHASED_ARRAY'):
        raise ValueError('Manual dossier required')
    indications=[v for v in data.get('indications',[]) if v.get('id')==indication_id]
    if len(indications)!=1:raise ValueError('Unique indication identifier required')
    indication=indications[0]
    if indication.get('diameter_mm') is not None or not indication.get('enabled',True):
        raise ValueError('An enabled planar indication is required')
    indication.setdefault('normal_tilt_deg',45.)
    indication.setdefault('roll_deg',0.)
    for key in FIELDS:indication[key]=number(indication.get(key),key)
    if variant is not None:
        key,value=variant
        if key not in ('length_mm','width_mm','orientation_deg','normal_tilt_deg','roll_deg'):
            raise ValueError('Unsupported variant parameter')
        value=number(value,key)
    geom=data['geometry'];radius=number(geom.get('main_OD_mm'),'main_OD_mm')/2
    thickness=number(geom.get('main_thickness_mm'),'main_thickness_mm')
    if not 0<thickness<radius:raise ValueError('Invalid pipe dimensions')
    az,z,heading=[number(pose.get(k),k) for k in ('azimuth_deg','z_mm','heading_deg')]
    plan=data['scan_plan']
    for value_,start,end in [(az,'azimuth_start_deg','azimuth_end_deg'),(z,'z_start_mm','z_end_mm')]:
        bounds=[number(plan.get(k),k) for k in (start,end)]
        if not min(bounds)<=value_<=max(bounds):raise ValueError('Pose outside scan bounds')
    if not -number(geom.get('main_length_mm'),'main_length_mm')/2<=z<=geom['main_length_mm']/2:
        raise ValueError('Pose outside pipe length')
    solid=Solid(number(density,'density_kg_m3'),number(longitudinal_speed,'VL_m_s'),number(data['material'].get('VT_m_s'),'VT_m_s'))
    freq=number(data['mwb'].get('frequency_MHz'),'frequency_MHz')
    if not 0.1<=freq<=10:raise ValueError('Supported frequency: 0.1–10 MHz')
    angle=math.radians(number(data['mwb'].get('refracted_angle_deg'),'refracted_angle_deg'))
    a,h=np.radians([az,heading]);radial=np.array([math.cos(a),math.sin(a),0.]);circ=np.array([-radial[1],radial[0],0.])
    along=math.cos(h)*np.array([0.,0.,1.])+math.sin(h)*circ
    # Explicit body-force source 0.1 mm below OD; NOT a wedge/contact source.
    source=(radius-.1)*radial+np.array([0.,0.,z])
    polarization=math.sin(angle)*radial+math.cos(angle)*along
    f=np.linspace(freq*.5e6,freq*1.5e6,257)
    weights=np.exp(-.5*((f-freq*1e6)/(freq*1e6*.5/2.355))**2)
    states=[('reference',indication)]
    if variant is not None:
        modified=copy.deepcopy(indication);modified[key]=value;states.append(('variant',modified))
    # Same spatial/time quadrature across the comparison, sized at highest f.
    wavelength=solid.shear/f[-1]*1000
    max_length=max(v['length_mm'] for _,v in states);max_width=max(v['width_mm'] for _,v in states)
    counts=(max(8,math.ceil(max_length*3/wavelength)),max(8,math.ceil(max_width*3/wavelength)))
    if max(counts)>100:raise ValueError('Surface exceeds supported quadrature; reduce dimensions/frequency')
    ports=[]
    for label,flaw in states:
        if not 0<flaw['depth_mm']<thickness:raise ValueError('Indication centre outside wall')
        fa=math.radians(flaw['azimuth_deg']);center=np.array([(radius-flaw['depth_mm'])*math.cos(fa),(radius-flaw['depth_mm'])*math.sin(fa),flaw['z_mm']])
        n,u=frame(flaw['azimuth_deg'],flaw['orientation_deg'],flaw['normal_tilt_deg'],flaw['roll_deg'])
        port=prepare(solid,[source],[polarization],[1.],center,n,u,flaw['length_mm'],flaw['width_mm'],counts,(radius,thickness),reflections)
        half_length=geom['main_length_mm']/2
        if any(abs(node['point_mm'][2])>=half_length for node in port['nodes']):raise ValueError('Crack surface outside pipe length')
        ports.append((label,flaw,port))
    # One shared absolute clock. Include all retained source-to-crack leg pairs.
    end_us=max(2*max(term['delay_s'] for node in p['nodes'] for term in node['terms'])*1e6 for _,_,p in ports)+4/freq
    if end_us>=.5/(f[1]-f[0])*1e6:raise ValueError('Frequency grid too coarse for this path length')
    time=np.linspace(0,end_us,math.ceil(end_us*freq*1.5*8)+1)
    results={}
    for label,flaw,port in ports:
        result=synthesize(port,f,weights,time)
        peak=int(np.argmax(result['envelope_displacement_m']))
        result.update(indication=flaw,model_domain=assess(freq,solid.longitudinal,solid.shear,flaw['length_mm'],flaw['width_mm']),peak_displacement_m=result['envelope_displacement_m'][peak],peak_time_us=float(time[peak]),surface_quadrature=list(counts))
        results[label]=result
    reference=results['reference']['peak_displacement_m'];change=None
    if variant is not None and reference>0:
        peak=results['variant']['peak_displacement_m'];change=20*math.log10(peak/reference) if peak>0 else None
    return dict(schema='BYTE_NDT_ELASTIC_DOSSIER_RESEARCH_V1',model=MODEL,operator_connected=False,
                calibration_status='NOT_APPLIED_MECHANICAL_FORCE_PORT_NO_MATCHING_PROBE_REFERENCE',
                dossier_indication_id=indication_id,pose=dict(pose),source_position_mm=source.tolist(),source_polarization=polarization.tolist(),
                material=dict(density_kg_m3=solid.density,VL_m_s=solid.longitudinal,VT_m_s=solid.shear),
                frequency_MHz=freq,geometry=copy.deepcopy(geom),source_inset_mm=.1,
                excitation_weights=(weights/weights.sum()).tolist(),harmonic_convention='exp(i*k.x-i*omega*t)',
                variant_parameter=list(variant) if variant else None,
                peak_change_db=change,results=results,
                scope='Read-only imported geometry. Effective internal force, radiative direct P/T fields; optional asymptotic single inner-wall reflection. Local open-crack Kirchhoff approximation, no uniform edge correction, wedge, junction or electrical calibration.')
