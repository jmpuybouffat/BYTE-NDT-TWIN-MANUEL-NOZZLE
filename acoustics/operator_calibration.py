"""Build numerical SDH calibration from the active force-port configuration.

Uses the same wedge Green source normalization as the operator RF. References
are factorized same-mode cylindrical responses, not measured instrument data.
The declared assumptions travel with the profile. No standards qualification.
"""
from copy import deepcopy
from time import perf_counter
import math
import numpy as np
from .elastic_interface import Solid
from .source_aperture import rectangular_aperture
from .wedge_paths import incident_angle_deg
from .wedge_sdh_port import prepare,MODEL
from .crack_broadband_3d import synthesize

SCHEMA='BYTE_NDT_ELASTIC_SDH_CALIBRATION_V1'
PHYSICS_KEYS=('steel_density','steel_longitudinal','wedge_density','wedge_longitudinal','wedge_shear','wedge_source_height','source_aperture','aperture_width_mm','aperture_height_mm','aperture_order')


def number(value,label):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
        raise ValueError('Finite numeric '+label+' required')
    return float(value)


def build(data,configuration,revision,progress=None):
    start=perf_counter();probe=deepcopy(data['mwb']);material=data['material'];block=deepcopy(data['block'])
    steel=Solid(number(configuration['steel_density'],'steel density'),number(configuration['steel_longitudinal'],'steel VL'),number(material['VT_m_s'],'steel VT'))
    wedge=Solid(*[number(configuration[k],k) for k in ('wedge_density','wedge_longitudinal','wedge_shear')])
    frequency=number(probe['frequency_MHz'],'frequency')*1e6
    angle=number(probe['refracted_angle_deg'],'angle')
    if not 1e6<=frequency<=5e6 or not 0<angle<80:
        raise ValueError('Direct TT calibration requires 1–5 MHz and an angle in (0,80) degrees')
    if block.get('reflections_before_target',0)!=0:raise ValueError('Elastic SDH calibration supports direct references only')
    length,width,thickness=[number(block[k],k) for k in ('length_mm','width_mm','thickness_mm')]
    if min(length,width,thickness)<=0:raise ValueError('Positive block dimensions required')
    holes=block['holes']
    if not isinstance(holes,list) or not 2<=len(holes)<=8:raise ValueError('Two to eight declared SDH references required')
    if len({h['id'] for h in holes})!=len(holes):raise ValueError('Distinct SDH identifiers required')
    f=np.linspace(frequency*.75,frequency*1.25,65);sigma=frequency*.25/2.355
    alpha=math.radians(incident_angle_deg(angle,wedge.longitudinal,steel.shear))
    height=number(configuration['wedge_source_height'],'wedge height')
    if height<=0:raise ValueError('Positive wedge height required')
    polarization=np.array([np.sin(alpha),0.,np.cos(alpha)])
    references=[];total=len(holes)*2
    for index,hole in enumerate(holes):
        x,depth,diameter,axial=[number(hole[k],k) for k in ('x_mm','depth_mm','diameter_mm','length_mm')]
        if min(depth,diameter,axial)<=0 or not diameter/2<depth<thickness-diameter/2 or not diameter/2<x<length-diameter/2 or axial>width:
            raise ValueError('SDH must remain inside the declared block')
        entry=x-depth*math.tan(math.radians(angle))
        if not 0<=entry<=length:raise ValueError('Nominal SDH entry lies outside the declared block')
        source=np.array([entry-height*np.tan(alpha),0.,-height])
        kind=configuration.get('source_aperture','POINT')
        if kind=='POINT':sources,pols,weights=np.array([source]),np.array([polarization]),np.array([1.])
        elif kind=='RECTANGULAR':
            sources,pols,weights=rectangular_aperture(source,polarization,[0,1,0],
                number(configuration['aperture_width_mm'],'aperture width'),number(configuration['aperture_height_mm'],'aperture height'),configuration.get('aperture_order',5))
        else:raise ValueError('Unknown mechanical aperture')
        args=dict(steel=steel,wedge=wedge,center_mm=[x,0.,depth],axis=[0.,1.,0.],radius_mm=diameter/2,length_mm=axial,
                  sources_mm=sources,polarizations=pols,weights=weights,mode='T')
        if progress:progress(index*2,total,'Référence élastique SDH / Elastic SDH reference '+str(hole['id']))
        field=prepare(**args,nodes=64);fine=prepare(**args,nodes=128)
        transfer=np.array([field.evaluate(float(v))['displacement_per_force_m_N'] for v in f])
        checks=np.array([fine.evaluate(float(f[i]))['displacement_per_force_m_N'] for i in [0,32,64]])
        refinement=float(np.linalg.norm(checks-transfer[[0,32,64]])/max(np.linalg.norm(checks),1e-300))
        if refinement>1e-5:raise ValueError('SDH axial quadrature is not converged; reference not activated')
        padding=3/(2*np.pi*sigma)*1e6
        low=2*min(field.delays_s)*1e6-padding;high=2*max(field.delays_s)*1e6+padding
        if high-low>=.5/(f[1]-f[0])*1e6:raise ValueError('SDH time window requires finer frequency grid')
        t=np.linspace(low,high,int(np.ceil((high-low)*f[-1]*1e-6*16))+1)
        rf=synthesize(f,transfer,np.exp(-.5*((f-frequency)/sigma)**2),t)
        peak=int(np.argmax(rf['envelope_displacement_m']));amplitude=rf['envelope_displacement_m'][peak]
        if not math.isfinite(amplitude) or amplitude<=0:raise ValueError('No usable TT reference response')
        rf.update(model=MODEL,scope=dict(field.metadata),reference_family='TT_DIRECT',response_kind='ELASTIC_CALIBRATION_REFERENCE',probe=deepcopy(probe),material=dict(density_kg_m3=steel.density,longitudinal_m_s=steel.longitudinal,shear_m_s=steel.shear),configuration=deepcopy(configuration))
        references.append(dict(id=hole['id'],hole=hole,probe_entry_mm=entry,path_mm=field.central_steel_path_mm,
            peak_time_us=float(t[peak]),peak_displacement_m=float(amplitude),rf=rf,
            relative_spectrum_refinement=refinement,assumptions=dict(field.metadata)))
        if progress:progress(index*2+2,total,'Référence SDH calculée / SDH reference calculated')
    references.sort(key=lambda r:r['peak_time_us'])
    times=np.array([r['peak_time_us'] for r in references]);paths=np.array([r['path_mm'] for r in references])
    if np.any(np.diff(times)<=0) or np.any(np.diff(paths)<=0):raise ValueError('Distinct increasing SDH times and paths required')
    slope,zero=np.linalg.lstsq(np.column_stack((paths,np.ones(len(paths)))),times,rcond=None)[0]
    residual=(times-zero)/slope-paths
    return dict(schema=SCHEMA,model='ELASTIC_SDH_CALIBRATION_PACKAGE',id='ELASTIC_SDH_'+str(int(start*1e6)),
        source_model=MODEL,source_engine_revision=revision,probe=probe,
        material=dict(density_kg_m3=steel.density,longitudinal_m_s=steel.longitudinal,shear_m_s=steel.shear),
        source_configuration={k:configuration[k] for k in PHYSICS_KEYS if k in configuration},
        reference_block=block,references=references,active=False,origin='NUMERICAL_ELASTIC_SDH_TT_DIRECT',
        time_readout=dict(zero_us=float(zero),equivalent_velocity_m_s=float(2000/slope),
            max_reference_residual_mm=float(max(abs(residual))),scope='TT_EQUIVALENT_DISTANCE_READOUT_NOT_MODEL_VELOCITY_CHANGE'),
        evaluation_seconds=perf_counter()-start,instrument_qualification=False,independent_measurements=False,
        scope='NUMERICAL_GAIN_TCG_FROM_FACTORIZED_ELASTIC_SDH_REFERENCE_NO_STANDARD_QUALIFICATION',
        limitations=['Beam uniformity over the SDH cross-section is assumed, not independently established.',
                    'Local axial obliquity correction and finite SDH end scattering are omitted.',
                    'The TT reference gain law is applied in clock time; converted echoes retain their raw phase.',
                    'Time readout is TT-equivalent, not a unique geometric distance for mixed L/T paths.',
                    'No V1 qualification, couplant model or bare nozzle backwall echo is supplied.'])
