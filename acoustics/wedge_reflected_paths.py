"""One wedge transmission followed by one free inner-wall reflection.

Four Fermat coordinates are solved together: the contact entry cannot be kept
at the direct-ray entry. Plane-slab geometry supplies an independent flat limit
for the concentric cylinder. No nozzle junction or multiple-bounce series.
"""
import math
import numpy as np
from .reflected_paths import segment_in_wall
from .reflected_green import reflection_dyad,stationary_factor
from .elastic_interface import solve


def _surface(parameters,geometry,radius,height):
    u,z=parameters
    if geometry=='plane':return np.array([u,z,height]),np.array([[1.,0.],[0.,1.],[0.,0.]]),np.zeros(3)
    a=u/radius;radial=np.array([math.cos(a),math.sin(a),0.])
    return radius*radial+np.array([0.,0.,z]),np.array([[-radial[1],0.],[radial[0],0.],[0.,1.]]),-radial/radius


def stationary_terms(parameters,source,target,velocities_mm_us,geometry='cylinder',outer_radius_mm=200.,thickness_mm=20.):
    """Analytic travel time, four-coordinate gradient and full coupled Hessian."""
    q,jq,kq=_surface(parameters[:2],geometry,outer_radius_mm,0.)
    r,jr,kr=_surface(parameters[2:],geometry,outer_radius_mm-thickness_mm,thickness_mm)
    c1,c2,c3=velocities_mm_us
    delta=[q-source,r-q,target-r];lengths=np.array([np.linalg.norm(d) for d in delta])
    if min(lengths)<1e-7:raise ValueError('Degenerate path leg')
    d1,d2,d3=np.array(delta)/lengths[:,None]
    matrices=[(np.eye(3)-np.outer(d,d))/(c*l) for d,c,l in zip((d1,d2,d3),(c1,c2,c3),lengths)]
    gq=d1/c1-d2/c2;gr=d2/c2-d3/c3
    h=np.empty((4,4));h[:2,:2]=jq.T@(matrices[0]+matrices[1])@jq
    h[2:,2:]=jr.T@(matrices[1]+matrices[2])@jr
    h[0,0]+=gq@kq;h[2,2]+=gr@kr
    h[:2,2:]=-jq.T@matrices[1]@jr;h[2:,:2]=h[:2,2:].T
    return q,r,float(np.sum(lengths/velocities_mm_us)),np.r_[jq.T@gq,jr.T@gr],h


def _record(source,target,speeds,mode_in,mode_out,geometry,outer,thickness_mm,q,r,time,g,h,iterations):
    inner=outer-thickness_mm
    delta=np.array([q-source,r-q,target-r]);lengths=np.linalg.norm(delta,axis=1);di,dm,do=delta/lengths[:,None]
    entry_normal=np.array([0.,0.,1.]) if geometry=='plane' else -np.r_[q[:2]/outer,0.]
    reflection_normal=np.array([0.,0.,1.]) if geometry=='plane' else -np.r_[r[:2]/inner,0.]
    if min(di@entry_normal,dm@entry_normal,dm@reflection_normal,-do@reflection_normal)<=1e-8:return None
    if geometry=='cylinder' and (not segment_in_wall(q,r,outer,inner) or not segment_in_wall(r,target,outer,inner)):return None
    snell_entry=np.linalg.norm((di-(di@entry_normal)*entry_normal)/speeds[0]-(dm-(dm@entry_normal)*entry_normal)/speeds[1])
    snell_reflection=np.linalg.norm((dm-(dm@reflection_normal)*reflection_normal)/speeds[1]-(do-(do@reflection_normal)*reflection_normal)/speeds[2])
    if max(snell_entry,snell_reflection)>1e-8:return None
    return dict(source_mm=source.tolist(),target_mm=target.tolist(),entry_mm=q.tolist(),reflection_mm=r.tolist(),
        directions=[di.tolist(),dm.tolist(),do.tolist()],inward_normal=entry_normal.tolist(),normal=reflection_normal.tolist(),
        lengths_mm=lengths.tolist(),velocities_m_s=(speeds*1000).tolist(),modes=['P',mode_in,mode_out],time_us=time,
        incidence_deg=math.degrees(math.acos(np.clip(di@entry_normal,-1,1))),
        reflection_incidence_deg=math.degrees(math.acos(np.clip(dm@reflection_normal,-1,1))),
        stationarity_residual_us_per_mm=float(np.linalg.norm(g)),snell_residuals_us_per_mm=[float(snell_entry),float(snell_reflection)],
        travel_time_hessian_s_per_m2=h.tolist(),contact_geometry=geometry,wall='inner',iterations=iterations,
        scope='SINGLE_TRANSMISSION_SINGLE_FREE_INNER_WALL_REFLECTION_NO_JUNCTION')


def solve_paths(steel,wedge,source_mm,target_mm,mode_in='T',mode_out='T',*,geometry='cylinder',outer_radius_mm=200.,thickness_mm=20.):
    """Find isolated non-grazing transmitted/reflected rays, not all wave fields.

    Deterministic multiple seeds are not an exhaustive-path proof. A missing
    geometrical ray is returned as an empty list, never a made-up delayed echo.
    """
    source,target=[np.asarray(p,float) for p in (source_mm,target_mm)]
    if any(p.shape!=(3,) or not np.isfinite(p).all() for p in (source,target)):
        raise ValueError('Finite source and target 3-vectors required')
    if geometry not in ('plane','cylinder') or mode_in not in ('P','T') or mode_out not in ('P','T'):
        raise ValueError('Plane/cylinder geometry and P/T modes required')
    if not all(math.isfinite(v) and v>0 for v in (outer_radius_mm,thickness_mm)) or (geometry=='cylinder' and thickness_mm>=outer_radius_mm):
        raise ValueError('Positive cylinder radius greater than wall thickness required')
    outer=outer_radius_mm;inner=outer-thickness_mm
    if geometry=='cylinder':
        if not np.linalg.norm(source[:2])>outer or not inner<np.linalg.norm(target[:2])<outer:raise ValueError('Source outside cylinder and target inside steel wall required')
        a1=math.atan2(source[1],source[0]);a2=math.atan2(target[1],target[0]);da=(a2-a1+np.pi)%(2*np.pi)-np.pi
        seeds=[np.array([outer*(a1+da*f),source[2]+(target[2]-source[2])*f,inner*(a1+da*.6),source[2]+(target[2]-source[2])*.6]) for f in (0.,.2,.5,.8,1.)]
    else:
        if not source[2]<0<target[2]<thickness_mm:raise ValueError('Plane wedge z<0, target within slab required')
        seeds=[np.r_[source[:2]*(1-f)+target[:2]*f,source[:2]*.4+target[:2]*.6] for f in (0.,.2,.5,.8,1.)]
    speeds=np.array([wedge.longitudinal,steel.speed(mode_in),steel.speed(mode_out)])/1000
    args=(source,target,speeds,geometry,outer,thickness_mm);results=[]
    for seed in seeds:
        p=seed.copy();converged=False
        for iteration in range(80):
            try:q,r,time,g,h=stationary_terms(p,*args)
            except ValueError:break
            residual=np.linalg.norm(g)
            if residual<1e-12:converged=True;break
            try:step=np.linalg.solve(h,-g)
            except np.linalg.LinAlgError:break
            bound=outer*.2
            if np.linalg.norm(step)>bound:step*=bound/np.linalg.norm(step)
            accepted=False
            for power in range(20):
                trial=p+step*2.**(-power)
                try:new=stationary_terms(trial,*args)
                except ValueError:continue
                if np.linalg.norm(new[3])<residual:p=trial;accepted=True;break
            if not accepted:break
        if not converged:continue
        record=_record(source,target,speeds,mode_in,mode_out,geometry,outer,thickness_mm,q,r,time,g,h,iteration+1)
        if record and not any(np.linalg.norm(q-np.array(item['entry_mm']))+np.linalg.norm(r-np.array(item['reflection_mm']))<1e-5 for item in results):results.append(record)
    return sorted(results,key=lambda p:p['time_us'])


def transmitted_reflected_green(wedge,steel,path,frequency_hz):
    """Three-leg point-force radiative dyad with global SV/SH transport.

    Spreading uses the complete 4 x 4 Fermat Hessian, including coupling between
    entry and reflection points. Multiplying two independent 1/r gains is wrong.
    """
    if not math.isfinite(frequency_hz) or frequency_hz<=0:raise ValueError('Positive frequency required')
    if len(path['modes'])!=3 or path['modes'][0]!='P':raise ValueError('P wedge source required')
    mi,mo=path['modes'][1:];cw=wedge.longitudinal;ca=steel.speed(mi);cb=steel.speed(mo)
    if not np.allclose(path['velocities_m_s'],[cw,ca,cb],rtol=1e-12,atol=0):raise ValueError('Path velocities disagree with materials')
    spreading,phase,signature=stationary_factor(path['travel_time_hessian_s_per_m2'])
    d1,d2,d3=np.array(path['directions']);n=np.array(path['inward_normal']);nr=np.array(path['normal'])
    ci=float(d1@n);ct=float(d2@n);cr=-float(d3@nr)
    if min(ci,ct,cr)<=1e-8:raise ValueError('Non-grazing transmitted/reflected path required')
    tangent=d1-ci*n
    if np.linalg.norm(tangent)<1e-12:
        axis=np.eye(3)[np.argmin(abs(n))];tangent=axis-n*(axis@n)
    tangent/=np.linalg.norm(tangent)
    e2=d2 if mi=='P' else ct*tangent-float(d2@tangent)*n
    channel=solve(wedge,'P',path['incidence_deg'],steel,frequency_hz)['channels']['T_P' if mi=='P' else 'T_SV']
    if channel['evanescent']:raise ValueError('Propagating transmission required')
    coefficient=complex(channel['real'],channel['imag'])
    reflected=reflection_dyad(steel,d2,d3,nr,mi,mo,frequency_hz)@e2
    l1,l2,l3=np.array(path['lengths_mm'])*.001
    amplitude=coefficient*ct*cr*spreading/(4*np.pi*wedge.density*cw**2*ca*cb*l1*l2*l3)
    dyad=amplitude*phase*np.outer(reflected,d1)*np.exp(2j*np.pi*frequency_hz*path['time_us']*1e-6)
    return dict(displacement_per_force_m_N=dyad,stationary_signature=signature,
        minimum_leg_wavelengths=float(min(l*f/c for l,c,f in zip((l1,l2,l3),(cw,ca,cb),(frequency_hz,)*3))),
        scope='HIGH_FREQUENCY_SINGLE_TRANSMISSION_SINGLE_FREE_WALL_REFLECTION_NO_CAUSTICS_NO_SURFACE_WAVES')


def reverse_reflected_transmitted_green(wedge,steel,path,frequency_hz):
    """Independently transport steel -> inner wall -> contact -> wedge P.

    This recalculates both interface coefficient systems and global travelling
    polarizations in the reverse direction. It does NOT transpose the forward
    field. Keeping this calculation separate tests density/velocity factors,
    conversion signs and stationary spreading by mechanical reciprocity.
    Only the wedge longitudinal component is selected, matching the forward
    source; an unrestricted wedge transverse source is a different port.
    """
    if not math.isfinite(frequency_hz) or frequency_hz<=0:raise ValueError('Positive frequency required')
    mi,mo=path['modes'][1:];cw=wedge.longitudinal;ca=steel.speed(mi);cb=steel.speed(mo)
    if not np.allclose(path['velocities_m_s'],[cw,ca,cb],rtol=1e-12,atol=0):raise ValueError('Path velocities disagree with materials')
    spreading,phase,signature=stationary_factor(path['travel_time_hessian_s_per_m2'])
    d1,d2,d3=np.array(path['directions']);n=-np.array(path['inward_normal']);nr=np.array(path['normal'])
    incident=-d2;outgoing=-d1;ci=float(incident@n);co=float(outgoing@n);cr=float(d2@nr)
    if min(ci,co,cr)<=1e-8:raise ValueError('Non-grazing reverse path required')
    tangent=incident-ci*n
    if np.linalg.norm(tangent)<1e-12:
        axis=np.eye(3)[np.argmin(abs(n))];tangent=axis-n*(axis@n)
    tangent/=np.linalg.norm(tangent)
    incoming=incident if mi=='P' else ci*tangent-float(incident@tangent)*n
    angle=math.degrees(math.acos(np.clip(ci,-1,1)))
    channel=solve(steel,'P' if mi=='P' else 'SV',angle,wedge,frequency_hz)['channels']['T_P']
    if channel['evanescent']:raise ValueError('Propagating reverse transmission required')
    coefficient=complex(channel['real'],channel['imag'])
    reflection=reflection_dyad(steel,-d3,-d2,nr,mo,mi,frequency_hz)
    l1,l2,l3=np.array(path['lengths_mm'])*.001
    amplitude=co*cr*spreading/(4*np.pi*steel.density*cb**2*ca*cw*l3*l2*l1)
    dyad=amplitude*phase*coefficient*(np.outer(outgoing,incoming)@reflection)*np.exp(2j*np.pi*frequency_hz*path['time_us']*1e-6)
    return dict(displacement_per_force_m_N=dyad,stationary_signature=signature,
                time_us=float(sum(l/c for l,c in zip((l3,l2,l1),(cb,ca,cw)))*1e6),
                scope='INDEPENDENT_REVERSE_TRANSPORT_STEEL_REFLECTION_TO_WEDGE_LONGITUDINAL_COMPONENT')
