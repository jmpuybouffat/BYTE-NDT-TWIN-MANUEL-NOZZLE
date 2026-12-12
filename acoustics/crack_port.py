"""Finite planar open-crack Kirchhoff response at a reciprocal force port.
Radiative point-force modes plus optional single inner-wall ray reflections.
Finite-surface quadrature; no wedge/electronics, closed-interface contact,
edge-uniform/GTD correction, multiple crack scattering or nozzle junction.
"""
import math
import numpy as np
try:
    from .elastic_crack import local_opening, traction_per_omega, rectangle_nodes
    from .elastic_green import reflected_green_geometry
    from .reflected_paths import solve_paths, segment_in_wall
except ImportError:
    from elastic_crack import local_opening, traction_per_omega, rectangle_nodes
    from elastic_green import reflected_green_geometry
    from reflected_paths import solve_paths, segment_in_wall


def prepare(solid,sources_mm,polarizations,weights,center_mm,normal,axis,length_mm,width_mm,
            counts=(16,8),pipe_geometry=None,reflections=False):
    sources=np.asarray(sources_mm,float);pols=np.asarray(polarizations,float);weights=np.asarray(weights,float)
    if sources.ndim!=2 or sources.shape[1]!=3 or pols.shape!=sources.shape or weights.shape!=(len(sources),):raise ValueError('Inconsistent aperture arrays')
    if not all(np.isfinite(v).all() for v in (sources,pols,weights)) or np.any(weights<0) or abs(weights.sum()-1)>1e-12:raise ValueError('Finite data and unit-sum force weights required')
    if np.any(abs(np.linalg.norm(pols,axis=1)-1)>1e-9):raise ValueError('Unit force polarizations required')
    points,areas=rectangle_nodes(center_mm,normal,axis,length_mm,width_mm,counts)
    normal=np.asarray(normal,float);normal/=np.linalg.norm(normal)
    if reflections and pipe_geometry is None:raise ValueError('Pipe geometry required for reflection terms')
    if pipe_geometry is not None:
        outer,thickness=pipe_geometry;inner=outer-thickness
        if not 0<inner<outer:raise ValueError('Invalid pipe dimensions')
        if any(not inner<np.linalg.norm(p[:2])<outer for p in np.concatenate((sources,points))):raise ValueError('Aperture and entire crack surface must be inside wall')
        if any(not segment_in_wall(a,q,outer,inner) for a in sources for q in points):raise ValueError('Bore-shadow diffraction not supported')
    prepared=[];labels=set();minimum_time_length=[]
    for q,area in zip(points,areas):
        fields=[]
        for source,pol,weight in zip(sources,pols,weights):
            delta=(q-source)*.001;distance=np.linalg.norm(delta)
            if distance<1e-6:raise ValueError('Crack intersects effective source')
            d=delta/distance;dd=np.outer(d,d)
            for mode,speed,projection in [('P',solid.longitudinal,dd),('T',solid.shear,np.eye(3)-dd)]:
                b=weight*(projection@pol)/(4*math.pi*solid.density*speed**2*distance)
                fields.append(('D_'+mode,mode,d,b,distance/speed))
                minimum_time_length.append(distance/speed)
            if reflections:
                for mi in ('P','T'):
                    for mo in ('P','T'):
                        for path in solve_paths(solid,source,q,mi,mo,outer,thickness):
                            b=weight*reflected_green_geometry(solid,path,outer,thickness)@pol
                            fields.append(('R_'+mi+mo,mo,np.array(path['directions'][-1]),b,path['time_us']*1e-6))
                            for leg,mode in zip(path['lengths_mm'],path['modes']):
                                c=solid.longitudinal if mode=='P' else solid.shear
                                minimum_time_length.append(leg*.001/c)
        terms=[]
        for label,mode,d,b,delay in fields:
            if np.linalg.norm(b)<1e-100:continue
            opening=local_opening(solid,mode,d,b,normal)
            traction=traction_per_omega(solid,d,b,normal,mode)
            terms.append(dict(label=label,opening=opening,traction=traction,delay_s=delay));labels.add(label)
        prepared.append(dict(point_mm=q,area_m2=float(area),terms=terms))
    return dict(solid=solid,nodes=prepared,labels=sorted(labels),minimum_leg_time_s=min(minimum_time_length),
        counts=counts,scope='RECIPROCAL_ELASTIC_KIRCHHOFF_OPEN_PLANAR_CRACK_EFFECTIVE_FORCE_PORT_V2',
        reflections=reflections,area_m2=float(sum(areas)))


def transfer(port,frequency_hz,components=False):
    if not math.isfinite(frequency_hz) or frequency_hz<=0:raise ValueError('Positive frequency required')
    w=2*math.pi*frequency_hz;total=0j;parts={}
    for node in port['nodes']:
        opening=np.zeros(3,complex);traction=np.zeros(3,complex);groups={}
        for term in node['terms']:
            phase=np.exp(1j*w*term['delay_s']);o=term['opening']*phase;t=term['traction']*phase
            opening+=o;traction+=t
            if components:
                groups.setdefault(term['label'],[np.zeros(3,complex),np.zeros(3,complex)])
                groups[term['label']][0]+=o;groups[term['label']][1]+=t
        # local_opening is minus the physical upper-minus-lower jump.
        total-=1j*w*node['area_m2']*np.dot(opening,traction)
        if components:
            for a,(oa,ta) in groups.items():
                for b,(ob,tb) in groups.items():
                    # Symmetric partition; sum over all ordered pairs equals total.
                    key=a+'|'+b
                    parts[key]=parts.get(key,0j)-.5j*w*node['area_m2']*(np.dot(oa,tb)+np.dot(ob,ta))
    return dict(displacement_per_force_m_N=complex(total),components=parts,
        minimum_leg_wavelengths=port['minimum_leg_time_s']*frequency_hz,
        scope=port['scope'],reflections=port['reflections'])



def spectrum(port,frequencies_hz):
    """Batched coherent surface integral, same physics as transfer().

    Limit temporary phase storage to roughly 200k complex values per chunk.
    No pose interpolation, dropped mode or changed quadrature/normalization.
    """
    f=np.asarray(frequencies_hz,float)
    if f.ndim!=1 or not len(f) or not np.isfinite(f).all() or np.any(f<=0):
        raise ValueError('Positive finite frequency array required')
    nodes=port['nodes'];count=len(nodes)
    terms=max((len(node['terms']) for node in nodes),default=0)
    if not count or not terms:raise ValueError('Prepared nonempty crack surface required')
    opening=np.zeros((count,terms,3),complex);traction=np.zeros_like(opening)
    delay=np.zeros((count,terms));area=np.array([node['area_m2'] for node in nodes])
    for i,node in enumerate(nodes):
        for j,term in enumerate(node['terms']):
            opening[i,j]=term['opening'];traction[i,j]=term['traction'];delay[i,j]=term['delay_s']
    chunk=max(1,min(32,200000//(count*terms)));result=np.empty(len(f),complex)
    for start in range(0,len(f),chunk):
        omega=2*math.pi*f[start:start+chunk]
        phase=np.exp(1j*omega[:,None,None]*delay[None,:,:])
        op=np.einsum('fnt,ntc->fnc',phase,opening,optimize=False)
        tr=np.einsum('fnt,ntc->fnc',phase,traction,optimize=False)
        result[start:start+chunk]=-1j*omega*np.einsum('fnc,fnc,n->f',op,tr,area,optimize=False)
    return result


def synthesize(port,frequencies_hz,weights,time_us):
    f=np.asarray(frequencies_hz,float);weights=np.asarray(weights,float);time=np.asarray(time_us,float)
    if f.ndim!=1 or weights.shape!=f.shape or len(f)<3 or not np.isfinite(f).all() or np.any(np.diff(f)<=0) or np.any(f<=0):raise ValueError('Increasing positive frequency array required')
    if not np.isfinite(weights).all() or np.any(weights<0) or weights.sum()<=0:raise ValueError('Nonnegative excitation weights required')
    if time.ndim!=1 or len(time)<2 or not np.isfinite(time).all() or np.any(np.diff(time)<=0):raise ValueError('Increasing time array required')
    if np.max(np.diff(time))*1e-6*f[-1]>.125:raise ValueError('At least 8 samples per highest frequency period required')
    if not np.allclose(np.diff(f),np.diff(f)[0]) or (time[-1]-time[0])*1e-6>=.5/np.diff(f)[0]:raise ValueError('Frequency grid too coarse/nonuniform for time window')
    weights=weights/weights.sum();values=spectrum(port,f)
    analytic=np.exp(-2j*np.pi*np.outer(time*1e-6,f))@(weights*values)
    return dict(frequency_hz=f.tolist(),time_us=time.tolist(),rf_displacement_m=analytic.real.tolist(),
        envelope_displacement_m=abs(analytic).tolist(),transfer_real_m_N=values.real.tolist(),transfer_imag_m_N=values.imag.tolist(),
        source='UNIT_ANALYTIC_FORCE_PULSE_1_N',scope=port['scope'],reflections=port['reflections'],
        minimum_leg_wavelengths=port['minimum_leg_time_s']*float(f[0]),operator_connected=False)
