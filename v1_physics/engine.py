"""Elastic V1 research port: wedge Green + local elastic surface Kirchhoff.

R100: illuminated concave free surface. Ø50: bonded steel/PMMA cylindrical
interface, local plane P/SV/SH boundary solve. SDH: exact infinite-cylinder
same-mode modal backscatter, finite axial illumination integral (as existing
SDH reference engine). No full block multiple scattering or edge diffraction.
No claim of a measured transducer, exact full-wave V1 or instrument calibration.
"""
import hashlib
import json
import math
from pathlib import Path
from time import perf_counter
import numpy as np
from numpy.polynomial.legendre import leggauss
from acoustics.elastic_interface import Solid
from acoustics.source_aperture import rectangular_aperture
from acoustics.wedge_paths import incident_angle_deg
from acoustics.wedge_sdh_port import prepare as prepare_sdh
from acoustics.crack_broadband_3d import synthesize
from .propagation import green,boundary_fields

MODEL='V1_ELASTIC_WEDGE_RAY_KIRCHHOFF_BROADBAND_V1'
SCOPE='LOCAL_ELASTIC_KIRCHHOFF_SINGLE_SCATTERING_NOT_FULL_BLOCK_GREEN'


def revision():
    root=Path(__file__).parent
    deps=['elastic_interface.py','source_aperture.py','wedge_paths.py','wedge_sdh_port.py','cavity_cylinder.py','crack_broadband_3d.py']
    return hashlib.sha256(b''.join(p.read_bytes() for p in sorted(root.glob('*.py')))+b''.join((root.parent/'acoustics'/p).read_bytes() for p in deps)).hexdigest()


SOURCE_REVISION_AT_IMPORT=revision()

def setup(data,configuration):
    stage=data.get('stage');front=data.get('front_mm');angle=data.get('nominal_angle_deg');freq=data.get('frequency_MHz')
    if stage not in ('R100','SDH','ANGLE'):raise ValueError('R100 / SDH / ANGLE required')
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in (front,angle,freq)) or not (0<=front<=300 and 30<=angle<=75 and 1<=freq<=5):raise ValueError('Finite front 0..300, T angle 30..75, frequency 1..5 required')
    steel=Solid(configuration['steel_density'],configuration['steel_longitudinal'],data['velocity_m_s'])
    wedge=Solid(configuration['wedge_density'],configuration['wedge_longitudinal'],configuration['wedge_shear'])
    height=float(configuration['wedge_source_height']);index=float(data.get('index_mm',8))
    if not .5<=height<=100 or not 0<=index<=25:raise ValueError('Invalid source height or mechanical datum')
    beta=math.radians(angle);alpha=math.radians(incident_angle_deg(angle,wedge.longitudinal,steel.shear))
    forward=1 if stage=='R100' else -1
    bottom=(stage=='ANGLE' and angle<=60) or (stage=='SDH' and (35+85*math.tan(beta)>290 or abs(85/math.cos(beta)-.75-100)<10))
    surface_z=100. if bottom else 0.;vertical=-1. if bottom else 1.
    entry_x=front-forward*index
    if not 0<=entry_x<=300:raise ValueError('Probe datum outside block')
    direction=np.array([forward*math.sin(alpha),0.,math.cos(alpha)])
    source=np.array([entry_x-forward*height*math.tan(alpha),0.,-height])
    order=data.get('aperture_order',7)
    if type(order) is not int or not 1<=order<=15:raise ValueError('Aperture order 1..15 required')
    width=float(data.get('aperture_width_mm',6));apheight=float(data.get('aperture_height_mm',6))
    if not .1<=width<=20 or not .1<=apheight<=20:raise ValueError('Aperture sizes .1..20 mm required')
    sources,pols,weights=rectangular_aperture(source,direction,[0,1,0],width,apheight,order)
    if np.max(sources[:,2])>=0:raise ValueError('Complete mechanical aperture must remain in wedge')
    # Local z enters steel from the selected contact face. Reflection in z is
    # an orthogonal coordinate change; physical vector dot products preserved.
    world=lambda q:np.asarray(q)*[1,1,vertical]+[0,0,surface_z]
    local=lambda q:(np.asarray(q)-[0,0,surface_z])*[1,1,vertical]
    return dict(stage=stage,front=front,angle=angle,freq=freq*1e6,steel=steel,wedge=wedge,
                sources=sources,pols=pols,weights=weights,local=local,world=world,
                entry=[entry_x,0,surface_z],bottom=bottom,index=index,height=height,
                aperture=dict(width_mm=width,height_mm=apheight,order=order,total_force_N=1.,model='COHERENT_INTERNAL_FORCE_APERTURE_NOT_PIEZOELECTRIC_PISTON'))


def surface(scene,angular=512,axial=32):
    """Gauss quadrature with illuminated-patch visibility checked per ray."""
    stage=scene['stage'];a,w=leggauss(angular);y,wy=leggauss(axial)
    if stage=='R100':
        lo=math.radians(25);hi=math.pi/2;theta=lo+(a+1)*(hi-lo)/2;r=100.
        points=np.stack((200+r*np.sin(theta),np.zeros_like(theta),r*np.cos(theta)),axis=-1)
        normals=np.stack((np.sin(theta),np.zeros_like(theta),np.cos(theta)),axis=-1)
        area=w*(hi-lo)/2*r
    else:
        # Whole cylindrical interface, not a moving patch following the probe.
        theta=(a+1)*math.pi;r=25.
        points=np.stack((35+r*np.cos(theta),np.zeros_like(theta),30+r*np.sin(theta)),axis=-1)
        normals=-np.stack((np.cos(theta),np.zeros_like(theta),np.sin(theta)),axis=-1)
        area=w*math.pi*r
    points=np.repeat(points,axial,axis=0);points[:,1]=np.tile(y*12.5,angular)
    normals=np.repeat(normals,axial,axis=0)
    areas=(area[:,None]*wy[None,:]*12.5*1e-6).ravel()
    return scene['local'](points),normals*[1,1,-1 if scene['bottom'] else 1],areas


def surface_spectrum(scene,frequencies,angular=512,axial=32,progress=None):
    steel,wedge=scene['steel'],scene['wedge'];points,normals,areas=surface(scene,angular,axial)
    second=None if scene['stage']=='R100' else Solid(1180,2730,1350)
    spectra={a+b:np.zeros(len(frequencies),complex) for a in ('P','T') for b in ('P','T')}
    delays=[];central=[];weights=scene['weights']
    # Bounded chunks; no persistent arrays proportional to all quadrature nodes
    # times all source/frequency combinations.
    for first in range(0,len(points),256):
        pt=points[first:first+256];normal=normals[first:first+256];area=areas[first:first+256];fields={}
        for mode in ('P','T'):
            u,time,d=green(steel,wedge,scene['sources'],scene['pols'],pt,mode)
            ui,ti,ut,tt=boundary_fields(steel,second,d,u,normal,mode)
            fields[mode]=(ui,ti,ut,tt,time)
            lit=np.sum(d*normal[:,None,:],axis=-1)>1e-8
            if np.any(lit):delays.extend([float(time[lit].min()),float(time[lit].max())])
        # Exact frequency batching, not interpolation or reduced quadrature.
        for k in range(0,len(frequencies),16):
            fs=frequencies[k:k+16];at={}
            for mode,(ui,ti,ut,tt,time) in fields.items():
                phase=np.exp(2j*np.pi*time[:,None,:]*fs[None,:,None])*weights[None,None,:]
                basis=np.concatenate((ui,ti,ut,tt),axis=-1)
                values=np.matmul(phase,basis).transpose(1,0,2)
                at[mode]=np.split(values,4,axis=-1)
            for mi in ('P','T'):
                for mo in ('P','T'):
                    ui,ti,_,_=at[mo];_,_,ut,tt=at[mi]
                    spectra[mi+mo][k:k+len(fs)]+=2j*np.pi*fs*np.sum(area[None,:]*(np.sum(ti*ut,axis=-1)-np.sum(ui*tt,axis=-1)),axis=1)
        if progress:progress(first+len(pt),len(points),'V1 : intégration élastique / elastic surface integral')
    if not delays:raise ValueError('No illuminated reflector surface')
    # Reciprocal Kirchhoff approximation: symmetric Tx/Rx boundary integral.
    # Local tangent-plane boundary fields are only asymptotic away from specular
    # incidence. Symmetrize explicitly, rather than claiming exact global Betti.
    mixed=(spectra['PT']+spectra['TP'])/2
    spectra['PT']=mixed.copy();spectra['TP']=mixed.copy()
    return spectra,min(delays)*2e6,max(delays)*2e6,dict(surface_nodes=len(points),angular_order=angular,axial_order=axial)


def sdh_spectrum(scene,frequencies,nodes=48,progress=None):
    fields={};spectra={mode+mode:np.zeros(len(frequencies),complex) for mode in ('P','T')}
    for mode in ('P','T'):
        fields[mode]=prepare_sdh(scene['steel'],scene['wedge'],scene['local']([35,0,85]),[0,1,0],.75,25,
                                 scene['sources'],scene['pols'],scene['weights'],mode=mode,nodes=nodes)
    for k,f in enumerate(frequencies):
        for mode,field in fields.items():spectra[mode+mode][k]=field.evaluate(f)['displacement_per_force_m_N']
        if progress and k%16==0:progress(k+1,len(frequencies),'V1 : SDH élastique / elastic SDH')
    times=[x*2e6 for field in fields.values() for x in field.delays_s]
    return spectra,min(times),max(times),dict(axial_nodes=nodes,converted_sdh_paths_included=False,
            model='EXACT_INFINITE_CYLINDER_SAME_MODE_FACTORIZED_FINITE_LENGTH',finite_end_scattering=False)


def field_map(scene,nx=48,nz=20):
    # Actual complex elastic Green sum at f0; no invented lobes/angle law.
    points=np.array([[(i+.5)*300/nx,0,(j+.5)*100/nz] for j in range(nz) for i in range(nx)])
    # Only cells in the steel portion of the documented cross-section.
    inside=np.ones(len(points),bool)
    x,z=points[:,0],points[:,2]
    inside&=(x<=200)|((x-200)**2+z*z<=100**2)
    inside&=((x-35)**2+(z-85)**2>.75**2)&((x-35)**2+(z-30)**2>25**2)
    displacement=np.zeros((len(points),3),complex)
    for mode in ('P','T'):
        u,time,_=green(scene['steel'],scene['wedge'],scene['sources'],scene['pols'],scene['local'](points),mode)
        field=np.einsum('ns,nsv->nv',np.exp(2j*np.pi*scene['freq']*time)*scene['weights'][None,:],u)
        displacement+=field
    amplitude=np.linalg.norm(displacement,axis=-1);reference=1e-12
    cells=[float(20*np.log10(max(v,1e-40)/reference)) if ok else None for v,ok in zip(amplitude,inside)]
    return dict(nx=nx,nz=nz,cells=cells,reference_displacement_m=reference,
                quantity='NORM_OF_COHERENT_P_PLUS_T_COMPLEX_DISPLACEMENT_AT_F0',normalization='FIXED_1_PM_PER_1_N_NOT_PER_POSE_NORMALIZED')


def calculate(data,configuration,progress=None):
    start=perf_counter();scene=setup(data,configuration);f0=scene['freq']
    # 513 frequencies permit a <256 us pulse window at 4 MHz / 50% band.
    count=data.get('frequency_count',513)
    if type(count) is not int or count not in (257,513,1025):raise ValueError('Frequency grid 257/513/1025 required')
    frequencies=np.linspace(.75*f0,1.25*f0,count)
    if scene['stage']=='SDH':
        nodes=data.get('axial_order',48)
        if type(nodes) is not int or not 8<=nodes<=128:raise ValueError('SDH axial order 8..128 required')
        spectra,low,high,quadrature=sdh_spectrum(scene,frequencies,nodes,progress)
    else:
        na=data.get('angular_order',384);ny=data.get('axial_order',32)
        if type(na) is not int or not 32<=na<=1536 or type(ny) is not int or not 8<=ny<=128:raise ValueError('Invalid surface quadrature')
        spectra,low,high,quadrature=surface_spectrum(scene,frequencies,na,ny,progress)
    # Only the selected echo arrival region is synthesized; all frequency samples
    # retained. No fitted Gaussian is drawn instead of the computed waveform.
    sigma=f0*.25/2.355;pad=4/(2*np.pi*sigma)*1e6
    time=np.arange(max(0,low-pad),high+pad,1e6/(8*frequencies[-1]))
    density=np.exp(-.5*((frequencies-f0)/sigma)**2)
    total=sum(spectra.values());rf=synthesize(frequencies,total,density,time)
    contributions={}
    for mode,spec in spectra.items():
        q=synthesize(frequencies,spec,density,time)
        contributions[mode]={k:q[k] for k in ('rf_displacement_m','envelope_displacement_m')}
    env=np.array(rf['envelope_displacement_m']);peak=int(np.argmax(env))
    tt=np.array(contributions['TT']['envelope_displacement_m']);tt_peak=int(np.argmax(tt))
    rf.update(excitation=dict(analytic_peak_force_N=1.,frequency_MHz=f0/1e6,amplitude_fwhm_fraction=.25,band_fraction=[.75,1.25]),omitted_contributions=['PT','TP'] if scene['stage']=='SDH' else [],tt_peak_time_us=float(time[tt_peak]),tt_peak_displacement_m=float(tt[tt_peak]),model=MODEL,scope=SCOPE,stage=scene['stage'],pose=dict(front_mm=scene['front'],entry_mm=scene['entry']),
              peak_time_us=float(time[peak]),peak_displacement_m=float(env[peak]),contributions=contributions,
              source_aperture=scene['aperture'],source_positions_mm=scene['sources'].tolist(),force_weights=scene['weights'].tolist(),
              material=dict(steel=vars(scene['steel']),wedge=vars(scene['wedge']),pmma=vars(Solid(1180,2730,1350))),
              quadrature=quadrature,field=field_map(scene) if data.get('field',True) else None,
              wedge_delay_basis='FERMAT_WEDGE_STEEL_PATHS_NO_DECLARED_CLOCK_DELAY_ADDED',
              input=data,engine_revision=SOURCE_REVISION_AT_IMPORT,evaluation_seconds=perf_counter()-start,
              instrument_qualification=False,operator_connected=True,
              assumptions=['HIGH_FREQUENCY_RADIATIVE_WEDGE_GREEN','IDEAL_BONDED_CONTACT',
                  'EFFECTIVE_INTERNAL_FORCE_APERTURE_NOT_MEASURED_TRANSDUCER',
                  'RECIPROCAL_SYMMETRIZED_LOCAL_PLANE_ELASTIC_KIRCHHOFF_FOR_R100_AND_PMMA',
                  'NO_BLOCK_MULTIPLE_REFLECTIONS_OR_EDGE_DIFFRACTION',
                  'SDH_SAME_MODE_ONLY_NO_CONVERTED_BISTATIC_OR_FINITE_END_SCATTERING',
                  'NO_ABSORPTION_GRAINS_COUPLANT_FILM_OR_ELECTRONICS'])
    return rf
