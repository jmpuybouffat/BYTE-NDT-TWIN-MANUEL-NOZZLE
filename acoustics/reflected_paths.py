"""Two-point Fermat paths with one free-cylinder reflection and chosen modes.
Analytic travel-time gradient/Hessian; numerical stationary-point search.
Returns geometrical paths and local plane-interface coefficients, NOT echoes.
Units: mm, us, m/s material speeds. Junctions and aperture radiation excluded.
"""
import math
import numpy as np
try:
    from .elastic_interface import solve
except ImportError:
    from elastic_interface import solve


def _speed(solid, mode):
    if mode not in ('P', 'T'):raise ValueError('Mode must be P or T')
    return (solid.longitudinal if mode=='P' else solid.shear)/1000


def stationary_terms(parameters, source, target, radius, speed_in, speed_out):
    u,z=parameters;angle=u/radius
    radial=np.array([math.cos(angle),math.sin(angle),0.])
    q=radius*radial+np.array([0.,0.,z])
    basis=np.array([[-math.sin(angle),math.cos(angle),0.],[0.,0.,1.]]).T
    gradient_xyz=np.zeros(3);hessian_xyz=np.zeros((3,3));time=0.
    for endpoint,speed in [(source,speed_in),(target,speed_out)]:
        delta=q-endpoint;length=np.linalg.norm(delta)
        if length<1e-7:raise ValueError('Degenerate reflection leg')
        d=delta/length;time+=length/speed
        gradient_xyz+=d/speed
        hessian_xyz+=(np.eye(3)-np.outer(d,d))/(speed*length)
    gradient=basis.T@gradient_xyz
    hessian=basis.T@hessian_xyz@basis
    hessian[0,0]+=np.dot(gradient_xyz,-radial/radius)
    return q,float(time),gradient,hessian


def segment_in_wall(a,b,outer,inner,tolerance=1e-6):
    delta=b[:2]-a[:2];den=np.dot(delta,delta)
    t=np.clip(-np.dot(a[:2],delta)/den,0,1) if den>1e-20 else 0.
    minimum=np.linalg.norm(a[:2]+t*delta)
    maximum=max(np.linalg.norm(a[:2]),np.linalg.norm(b[:2]))
    return minimum>=inner-tolerance and maximum<=outer+tolerance


def solve_paths(solid, source_mm, target_mm, mode_in='T', mode_out='T',
                outer_radius_mm=200., thickness_mm=20., wall='inner',
                frequency_hz=4e6):
    """Find admissible stationary paths from deterministic angular seeds.

    Search is not a proof of exhaustiveness. Arc length and axial coordinate
    parameterize the reflection point. Local Snell residual and whole-leg wall
    visibility are checked; a stationary point crossing the bore is rejected.
    """
    source=np.asarray(source_mm,float);target=np.asarray(target_mm,float)
    if source.shape!=(3,) or target.shape!=(3,) or not np.isfinite(source).all() or not np.isfinite(target).all():
        raise ValueError('Finite source and target 3-vectors required')
    if not (math.isfinite(outer_radius_mm) and math.isfinite(thickness_mm) and 0<thickness_mm<outer_radius_mm):
        raise ValueError('Invalid pipe dimensions')
    if wall not in ('inner','outer') or not math.isfinite(frequency_hz) or frequency_hz<=0:
        raise ValueError('Invalid interface or frequency')
    outer=outer_radius_mm;inner=outer-thickness_mm;radius=inner if wall=='inner' else outer
    for p in (source,target):
        if not inner-1e-7<=np.linalg.norm(p[:2])<=outer+1e-7:raise ValueError('Endpoint outside pipe wall')
    c1,c2=_speed(solid,mode_in),_speed(solid,mode_out)
    a1=math.atan2(source[1],source[0]);a2=math.atan2(target[1],target[0]);delta=(a2-a1+math.pi)%(2*math.pi)-math.pi
    seeds=[a1+delta*f for f in (0,.25,.5,.75,1)]+[a1+delta/2+math.pi]
    results=[]
    for angle in seeds:
        p=np.array([radius*angle,(source[2]+target[2])/2])
        converged=False
        for iteration in range(60):
            try:q,time,gradient,hessian=stationary_terms(p,source,target,radius,c1,c2)
            except ValueError:break
            residual=np.linalg.norm(gradient)
            if residual<1e-10:converged=True;break
            try:step=np.linalg.solve(hessian,-gradient)
            except np.linalg.LinAlgError:break
            bound=outer*.25
            if np.linalg.norm(step)>bound:step*=bound/np.linalg.norm(step)
            accepted=False
            for power in range(18):
                trial=p+step*2.**(-power)
                try:new=stationary_terms(trial,source,target,radius,c1,c2)
                except ValueError:continue
                if np.linalg.norm(new[2])<residual:
                    p=trial;accepted=True;break
            if not accepted:break
        if not converged:continue
        l1=np.linalg.norm(q-source);l2=np.linalg.norm(target-q)
        d1=(q-source)/l1;d2=(target-q)/l2
        n=np.array([q[0],q[1],0.])/radius*(1 if wall=='outer' else -1)
        ci=float(np.dot(d1,n));co=-float(np.dot(d2,n))
        if ci<=1e-8 or co<=1e-8:continue
        if not segment_in_wall(source,q,outer,inner) or not segment_in_wall(q,target,outer,inner):continue
        tangent_in=(d1-ci*n)/c1;tangent_out=(d2+co*n)/c2
        snell=float(np.linalg.norm(tangent_in-tangent_out))
        if snell>1e-8:continue
        if any(np.linalg.norm(q-np.array(r['reflection_mm']))<1e-5 for r in results):continue
        theta=math.degrees(math.acos(np.clip(ci,-1,1)))
        interface=solve(solid,'P' if mode_in=='P' else 'SV',theta,frequency_hz=frequency_hz)
        channel=interface['channels']['R_P' if mode_out=='P' else 'R_SV']
        if channel['evanescent']:continue
        results.append(dict(source_mm=source.tolist(),target_mm=target.tolist(),reflection_mm=q.tolist(),
            modes=[mode_in,mode_out],wall=wall,lengths_mm=[float(l1),float(l2)],
            time_us=time,incidence_deg=theta,outgoing_deg=math.degrees(math.acos(np.clip(co,-1,1))),
            normal=n.tolist(),directions=[d1.tolist(),d2.tolist()],
            coefficient_basis='LOCAL_P_OR_SV_DISPLACEMENT_NOT_GLOBAL_TRANSDUCER_RESPONSE',
            interface_coefficient=channel,stationarity_residual_us_per_mm=float(residual),
            snell_residual_us_per_mm=snell,iterations=iteration+1,
            scope='GEOMETRIC_PROPAGATION_ONLY_NO_FLAW_SCATTERING_NO_APERTURE_RECEPTION'))
    return sorted(results,key=lambda r:r['time_us'])


def reciprocal_pair(solid, path, outer_radius_mm=200., thickness_mm=20.):
    """Verify the reverse propagation path. This does not prescribe flaw scattering."""
    reverse=solve_paths(solid,path['target_mm'],path['source_mm'],
        mode_in=path['modes'][1],mode_out=path['modes'][0],
        outer_radius_mm=outer_radius_mm,thickness_mm=thickness_mm,wall=path['wall'])
    matches=[p for p in reverse if np.linalg.norm(np.array(p['reflection_mm'])-path['reflection_mm'])<1e-5]
    if not matches:raise ValueError('Reciprocal stationary path not recovered')
    back=matches[0]
    return dict(forward=path,reverse=back,round_trip_time_us=path['time_us']+back['time_us'],
                time_reciprocity_error_us=abs(path['time_us']-back['time_us']),
                interpretation='Reciprocal propagation pair only; target mode coupling, radiation and receiver sensitivity not supplied')
