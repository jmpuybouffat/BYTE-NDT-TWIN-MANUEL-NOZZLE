"""Two-point wedge-to-steel refraction paths: planar and cylindrical contact.

Reuses Snell pairing from the blade-root engine (Rexolite L / steel S).
All dimensions mm, velocities m/s, times us. A wedge point source and a contact
surface are explicit inputs: an exact commercial wedge shape is not inferred.
These are ray timing and local interface coefficients, NOT received RF.
"""
import math
import numpy as np
from .reflected_paths import stationary_terms,segment_in_wall
from .elastic_interface import solve


def incident_angle_deg(refracted_deg,wedge_longitudinal_m_s,steel_mode_m_s):
    """Strict Snell counterpart of the root engine's Rexolite angle pairing.

    No clipping of an impossible propagating wave into a fictitious 90° ray.
    Material speed is supplied, not certified from the material name.
    """
    if not all(math.isfinite(v) for v in (refracted_deg,wedge_longitudinal_m_s,steel_mode_m_s)) or not 0<=refracted_deg<90 or min(wedge_longitudinal_m_s,steel_mode_m_s)<=0:
        raise ValueError('Angle in [0,90) and positive finite velocities required')
    value=wedge_longitudinal_m_s/steel_mode_m_s*math.sin(math.radians(refracted_deg))
    if value>=1:raise ValueError('No propagating incident ray for these inputs')
    return math.degrees(math.asin(value))


def _point(value):
    p=np.asarray(value,float)
    if p.shape!=(3,) or not np.isfinite(p).all():raise ValueError('Finite 3-vector required')
    return p


def _channel(steel,mode,angle,frequency_hz,wedge_solid,wedge_speed):
    if wedge_solid is None:return None
    if not math.isclose(wedge_solid.longitudinal,wedge_speed,rel_tol=1e-12):
        raise ValueError('Declared wedge solid and propagation speed disagree')
    interface=solve(wedge_solid,'P',angle,steel,frequency_hz)
    return dict(interface=interface,selected_channel='T_P' if mode=='P' else 'T_SV',
                contact='PERFECTLY_BONDED_LOCAL_PLANE_SOLID_INTERFACE_NO_COUPLANT_FILM',
                scope='LOCAL_DISPLACEMENT_COEFFICIENT_NOT_TRANSDUCER_GAIN')


def _record(source,target,entry,normal,c1,c2,mode,steel,frequency_hz,wedge_solid):
    first=entry-source;second=target-entry;l1=np.linalg.norm(first);l2=np.linalg.norm(second)
    d1=first/l1;d2=second/l2
    cos1=float(d1@normal);cos2=float(d2@normal)
    if min(cos1,cos2)<=0:raise ValueError('Ray does not enter the steel')
    tangent1=(d1-cos1*normal)/(c1/1000);tangent2=(d2-cos2*normal)/(c2/1000)
    angle=math.degrees(math.acos(np.clip(cos1,-1,1)))
    return dict(source_mm=source.tolist(),target_mm=target.tolist(),entry_mm=entry.tolist(),
                inward_normal=normal.tolist(),directions=[d1.tolist(),d2.tolist()],
                modes=['P',mode],velocities_m_s=[float(c1),float(c2)],lengths_mm=[float(l1),float(l2)],
                time_us=float(l1/(c1/1000)+l2/(c2/1000)),
                incidence_deg=angle,refracted_deg=math.degrees(math.acos(np.clip(cos2,-1,1))),
                snell_residual_us_per_mm=float(np.linalg.norm(tangent1-tangent2)),
                transmission=_channel(steel,mode,angle,frequency_hz,wedge_solid,c1),
                scope='GEOMETRIC_REFRACTION_AND_LOCAL_INTERFACE_ONLY_NO_RF_NO_APERTURE_NO_JUNCTION')


def planar_path(steel,source_mm,target_mm,wedge_longitudinal_m_s,mode='T',frequency_hz=4e6,wedge_solid=None):
    """Fermat minimum through z=0, wedge z<0, steel z>0.

    The unknown entry is solved for the two endpoints, rather than appending
    a nominal wedge delay to an unchanged steel-only trajectory.
    """
    source=_point(source_mm);target=_point(target_mm)
    if not source[2]<0<target[2]:raise ValueError('Source in wedge z<0 and target in steel z>0 required')
    if mode not in ('P','T') or not math.isfinite(wedge_longitudinal_m_s) or wedge_longitudinal_m_s<=0 or not math.isfinite(frequency_hz) or frequency_hz<=0:
        raise ValueError('P or T mode and positive finite speed/frequency required')
    c1=wedge_longitudinal_m_s/1000;c2=(steel.longitudinal if mode=='P' else steel.shear)/1000
    delta=target[:2]-source[:2];span=np.linalg.norm(delta);h1=-source[2];h2=target[2]
    if span==0:distance=0.
    else:
        lo=0.;hi=np.nextafter(min(1/c1,1/c2),0)
        for _ in range(100):
            p=(lo+hi)/2
            predicted=h1*p*c1/np.sqrt(1-(p*c1)**2)+h2*p*c2/np.sqrt(1-(p*c2)**2)
            if predicted<span:lo=p
            else:hi=p
        p=(lo+hi)/2;distance=h1*p*c1/np.sqrt(1-(p*c1)**2)
    entry=np.r_[source[:2]+(delta/span*distance if span else np.zeros(2)),0.]
    result=_record(source,target,entry,np.array([0.,0.,1.]),wedge_longitudinal_m_s,c2*1000,mode,steel,frequency_hz,wedge_solid)
    l1,l2=result['lengths_mm'];d1,d2=np.array(result['directions'])
    hessian=(np.eye(2)-np.outer(d1[:2],d1[:2]))/(c1*l1)+(np.eye(2)-np.outer(d2[:2],d2[:2]))/(c2*l2)
    # us/mm² is numerically equal to s/m².
    result['travel_time_hessian_s_per_m2']=hessian.tolist()
    result['contact_geometry']='PLANE_Z_ZERO';return result


def cylinder_paths(steel,source_mm,target_mm,wedge_longitudinal_m_s,mode='T',outer_radius_mm=200.,thickness_mm=20.,frequency_hz=4e6,wedge_solid=None,visibility=None):
    """Admissible stationary refraction paths through the cylinder outside wall.

    Source in a homogeneous wedge outside the cylinder; target within steel.
    A conforming contact and no intermediate film are assumed. Search is not
    a proof of exhaustiveness; wall visibility and Snell residual are checked.
    """
    source=_point(source_mm);target=_point(target_mm)
    if mode not in ('P','T') or not all(math.isfinite(v) and v>0 for v in (wedge_longitudinal_m_s,outer_radius_mm,thickness_mm,frequency_hz)) or thickness_mm>=outer_radius_mm:
        raise ValueError('Invalid geometry, mode, frequency or wedge velocity')
    radius=outer_radius_mm;inner=radius-thickness_mm
    if np.linalg.norm(source[:2])<=radius or np.linalg.norm(target[:2])<=inner or (visibility is None and np.linalg.norm(target[:2])>=radius):
        raise ValueError('Source outside cylinder and target strictly inside steel wall required')
    c1=wedge_longitudinal_m_s/1000;c2=(steel.longitudinal if mode=='P' else steel.shear)/1000
    a1=math.atan2(source[1],source[0]);a2=math.atan2(target[1],target[0]);delta=(a2-a1+np.pi)%(2*np.pi)-np.pi
    visible=math.acos(radius/np.linalg.norm(source[:2]))
    seeds=[a1+float(np.clip(delta*f,-.9*visible,.9*visible)) for f in (0,.25,.5,.75,1)]
    results=[]
    for angle in seeds:
        p=np.array([radius*angle,(source[2]+target[2])/2])
        converged=False
        for iteration in range(80):
            try:q,time,gradient,hessian=stationary_terms(p,source,target,radius,c1,c2)
            except ValueError:break
            residual=np.linalg.norm(gradient)
            if residual<1e-10:converged=True;break
            try:step=np.linalg.solve(hessian,-gradient)
            except np.linalg.LinAlgError:break
            if np.linalg.norm(step)>radius*.2:step*=radius*.2/np.linalg.norm(step)
            accepted=False
            for power in range(20):
                trial=p+step*2.**(-power)
                try:new=stationary_terms(trial,source,target,radius,c1,c2)
                except ValueError:continue
                if np.linalg.norm(new[2])<residual:p=trial;accepted=True;break
            if not accepted:break
        if not converged:continue
        inward=-np.r_[q[:2]/radius,0.]
        if ((q-source)@inward<=0 or (target-q)@inward<=0 or (visibility is None and not segment_in_wall(q,target,radius,inner))):
            continue
        if any(np.linalg.norm(q-np.array(r['entry_mm']))<1e-5 for r in results):continue
        result=_record(source,target,q,inward,wedge_longitudinal_m_s,c2*1000,mode,steel,frequency_hz,wedge_solid)
        if result['snell_residual_us_per_mm']>1e-8:continue
        result.update(contact_geometry='CYLINDER_OUTER_WALL',stationarity_residual_us_per_mm=float(residual),iterations=iteration+1,travel_time_hessian_s_per_m2=hessian.tolist())
        if visibility is not None and not visibility(result):continue
        results.append(result)
    return sorted(results,key=lambda r:r['time_us'])



def transmitted_green(wedge_solid,steel,path,frequency_hz):
    """High-frequency transmitted point-force Green dyad, in m/N.

    Longitudinal radiation in the wedge; P or in-plane SV in steel. Spreading
    comes from the two-dimensional Fermat Hessian, not an arbitrary 1/r factor.
    Local perfectly bonded interface; no fluid layer or wedge-side reverberation.
    Rejects caustics/non-minimal paths. This is a ray approximation, not the
    exact two-solid Green tensor or a complete received crack response.
    """
    if not math.isfinite(frequency_hz) or frequency_hz<=0:raise ValueError('Positive frequency required')
    if path.get('modes') not in (['P','P'],['P','T']):raise ValueError('Wedge P to steel P/T path required')
    c1=wedge_solid.longitudinal;c2=steel.longitudinal if path['modes'][1]=='P' else steel.shear
    if not np.allclose(path['velocities_m_s'],[c1,c2],rtol=1e-12,atol=0):raise ValueError('Path velocities disagree with materials')
    hessian=np.asarray(path['travel_time_hessian_s_per_m2'],float)
    if hessian.shape!=(2,2) or not np.isfinite(hessian).all() or np.min(np.linalg.eigvalsh(hessian))<=0:
        raise ValueError('Positive stationary Hessian required; caustics not supported')
    n=np.array(path['inward_normal']);d1,d2=np.array(path['directions']);cos1=float(d1@n);cos2=float(d2@n)
    tangent=d1-cos1*n
    if np.linalg.norm(tangent)<1e-12:
        axis=np.eye(3)[np.argmin(abs(n))];tangent=axis-n*(axis@n)
    tangent/=np.linalg.norm(tangent)
    e1=d1
    e2=d2 if path['modes'][1]=='P' else cos2*tangent-float(d2@tangent)*n
    interface=solve(wedge_solid,'P',path['incidence_deg'],steel,frequency_hz)
    channel=interface['channels']['T_P' if path['modes'][1]=='P' else 'T_SV']
    if channel['evanescent']:raise ValueError('A propagating transmitted ray is required')
    coefficient=complex(channel['real'],channel['imag'])
    l1,l2=np.array(path['lengths_mm'])*.001
    amplitude=coefficient*cos2/(4*np.pi*wedge_solid.density*c1*c1*c2*l1*l2*np.sqrt(np.linalg.det(hessian)))
    dyad=amplitude*np.outer(e2,e1)*np.exp(2j*np.pi*frequency_hz*path['time_us']*1e-6)
    return dict(displacement_per_force_m_N=dyad,transmission=channel,
                minimum_leg_wavelengths=float(min(l1*frequency_hz/c1,l2*frequency_hz/c2)),
                scope='HIGH_FREQUENCY_SINGLE_TRANSMISSION_LOCAL_BONDED_CONTACT_NO_COUPLANT_NO_RF')
