"""High-frequency elastic ray branches in a straight cylindrical pipe wall.
Exact cylinder intersections; local planar free-surface elastic coefficients.
Not a nozzle-junction solver, beam-spreading model or received-signal model.
World mm, time us, material speeds m/s. Complex displacement polarizations.
"""
import cmath
import math
import numpy as np
from elastic_interface import solve


def unit(vector):
    v = np.asarray(vector, dtype=float)
    if v.shape != (3,) or not np.isfinite(v).all() or np.linalg.norm(v) < 1e-14:
        raise ValueError('Finite nonzero 3-vector required')
    return v / np.linalg.norm(v)


def coefficient(channel):
    return complex(channel['real'], channel['imag'])


def free_reflect(solid, mode, direction, displacement, normal, frequency_hz=4e6):
    """Reflect an incident P or T ray, resolving T into local SV and SH.

    Normal points out of the solid. Evanescent converted fields influence the
    solved boundary coefficients but are not emitted as propagating rays.
    Displacement coefficients include interface phase, not propagation phase.
    Energy ratios use normal flux; geometric beam spreading is not included.
    """
    if mode not in ('P', 'T'):
        raise ValueError('Mode must be P or T')
    d, n = unit(direction), unit(normal)
    v = np.asarray(displacement, dtype=complex)
    if v.shape != (3,) or not np.isfinite(v).all() or np.vdot(v,v).real <= 0:
        raise ValueError('Finite nonzero displacement required')
    if mode == 'P' and np.linalg.norm(v-np.dot(v,d)*d) > 1e-9*np.linalg.norm(v):
        raise ValueError('P displacement must be longitudinal')
    if mode == 'T' and abs(np.dot(v,d)) > 1e-9*np.linalg.norm(v):
        raise ValueError('T displacement must be transverse')
    cosine = float(np.dot(d,n))
    if cosine <= 1e-9:
        raise ValueError('Incident ray must approach the boundary, away from grazing')
    cosine = min(1., cosine)
    tangent_vector = d-cosine*n
    sine = float(np.linalg.norm(tangent_vector))
    if sine > 1e-10:
        tangent = tangent_vector/sine
    else:
        axis = np.eye(3)[np.argmin(abs(n))]
        tangent = unit(np.cross(axis,n))
    sh = np.cross(n,tangent)
    sv_in = cosine*tangent-sine*n
    angle = math.degrees(math.atan2(sine,cosine))
    incident_speed = solid.longitudinal if mode == 'P' else solid.shear
    result = solve(solid, 'P' if mode == 'P' else 'SV', angle, frequency_hz=frequency_hz)
    channels = result['channels']
    projected = np.dot(v,d) if mode == 'P' else np.dot(v,sv_in)
    inc_flux = incident_speed*cosine*np.vdot(v,v).real
    branches = []
    for outgoing, key, speed in [('P','R_P',solid.longitudinal),('T','R_SV',solid.shear)]:
        if channels[key]['evanescent']:
            continue
        out_sine = sine*speed/incident_speed
        out_cosine = math.sqrt(max(0.,1-out_sine*out_sine))
        if out_cosine < 1e-12:
            continue  # zero normal energy flux at critical incidence
        out_direction = out_sine*tangent-out_cosine*n
        if outgoing == 'P':
            polarization = coefficient(channels[key])*projected*out_direction
        else:
            sv_out = -out_cosine*tangent-out_sine*n
            polarization = coefficient(channels[key])*projected*sv_out
            if mode == 'T':
                sh_result = solve(solid,'SH',angle,frequency_hz=frequency_hz)
                polarization += coefficient(sh_result['channels']['R_SH'])*np.dot(v,sh)*sh
        energy = speed*out_cosine*np.vdot(polarization,polarization).real/inc_flux
        if energy > 1e-15:
            branches.append(dict(mode=outgoing,direction=out_direction,
                displacement=polarization,energy_ratio=float(energy),angle_deg=math.degrees(math.asin(min(1.,out_sine)))))
    return dict(branches=branches,incidence_deg=angle,
        energy_sum=sum(b['energy_ratio'] for b in branches),
        converted_p_evanescent=mode=='T' and channels['R_P']['evanescent'])


def first_wall(position, direction, outer_radius_mm, inner_radius_mm):
    """Nearest positive cylinder intersection, excluding the starting boundary."""
    p, d = np.asarray(position,float), unit(direction)
    a = float(np.dot(d[:2],d[:2]))
    if a < 1e-16:
        return None
    b = 2*float(np.dot(p[:2],d[:2]))
    hits = []
    for name,radius in [('inner',inner_radius_mm),('outer',outer_radius_mm)]:
        c = float(np.dot(p[:2],p[:2])-radius*radius)
        discriminant = b*b-4*a*c
        if discriminant < 0:
            continue
        root = math.sqrt(max(0.,discriminant))
        for distance in [(-b-root)/(2*a),(-b+root)/(2*a)]:
            if distance > 1e-7:
                point = p+distance*d
                radial = unit([point[0],point[1],0])
                normal = radial if name=='outer' else -radial
                if np.dot(d,normal) > 1e-9:
                    hits.append((distance,point,normal,name))
    return min(hits,key=lambda h:h[0]) if hits else None


def trace(solid, outer_radius_mm=200., thickness_mm=20., length_mm=800.,
          azimuth_deg=-50., z_mm=-100., angle_deg=45., heading_deg=0.,
          mode='T', polarization='SV', max_reflections=2, min_energy=1e-10,
          frequency_hz=4e6):
    values=(outer_radius_mm,thickness_mm,length_mm,azimuth_deg,z_mm,angle_deg,heading_deg,frequency_hz,min_energy)
    if not all(math.isfinite(x) for x in values):raise ValueError('Finite parameters required')
    if not 0<thickness_mm<outer_radius_mm or length_mm<=0 or abs(z_mm)>=length_mm/2:
        raise ValueError('Invalid pipe dimensions or entry')
    if not 0<=angle_deg<89.9 or mode not in ('P','T') or polarization not in ('SV','SH'):
        raise ValueError('Invalid launch mode, polarization or angle')
    if frequency_hz<=0 or not 0<=min_energy<1 or not isinstance(max_reflections,int) or not 0<=max_reflections<=8:
        raise ValueError('Invalid numerical controls')
    a,h,theta=map(math.radians,(azimuth_deg,heading_deg,angle_deg))
    radial=np.array([math.cos(a),math.sin(a),0.]);circum=np.array([-math.sin(a),math.cos(a),0.])
    forward=math.cos(h)*np.array([0.,0.,1.])+math.sin(h)*circum
    direction=math.sin(theta)*forward-math.cos(theta)*radial
    displacement=direction if mode=='P' else (math.cos(theta)*forward+math.sin(theta)*radial if polarization=='SV' else np.cross(-radial,forward))
    pending=[dict(position=outer_radius_mm*radial+np.array([0.,0.,z_mm]),direction=direction,
        displacement=np.asarray(displacement,complex),mode=mode,energy=1.,time=0.,depth=0,history=[])]
    segments=[];leaves=[];discarded=0.
    while pending:
        state=pending.pop();d=state['direction'];p=state['position']
        hit=first_wall(p,d,outer_radius_mm,outer_radius_mm-thickness_mm)
        end_distance=((length_mm/2 if d[2]>0 else -length_mm/2)-p[2])/d[2] if abs(d[2])>1e-14 else math.inf
        escaped=hit is None or end_distance<hit[0]
        distance=end_distance if escaped else hit[0]
        if not math.isfinite(distance) or distance<=0:raise ValueError('Ray has no forward boundary')
        end=p+distance*d
        speed=solid.longitudinal if state['mode']=='P' else solid.shear
        dt=1000*distance/speed
        propagated=state['displacement']*cmath.exp(2j*math.pi*frequency_hz*distance/(1000*speed))
        segment=dict(start_mm=p.tolist(),end_mm=end.tolist(),length_mm=distance,
            mode=state['mode'],energy_fraction=state['energy'],start_time_us=state['time'],end_time_us=state['time']+dt,
            direction=d.tolist(),displacement_real=propagated.real.tolist(),displacement_imag=propagated.imag.tolist(),
            hit='axial_domain_exit' if escaped else hit[3],history=state['history'])
        segments.append(segment)
        if escaped or state['depth']==max_reflections:
            leaves.append(segment);continue
        reflected=free_reflect(solid,state['mode'],d,propagated,hit[2],frequency_hz)
        for branch in reflected['branches']:
            energy=state['energy']*branch['energy_ratio']
            if energy<=min_energy:discarded+=energy;continue
            pending.append(dict(position=end,direction=branch['direction'],displacement=branch['displacement'],
                mode=branch['mode'],energy=energy,time=segment['end_time_us'],depth=state['depth']+1,
                history=state['history']+[dict(surface=hit[3],incident_mode=state['mode'],outgoing_mode=branch['mode'],
                    incidence_deg=reflected['incidence_deg'],energy_ratio=branch['energy_ratio'],
                    converted_p_evanescent=reflected['converted_p_evanescent'])]))
    return dict(model='CYLINDRICAL_3D_ELASTIC_GEOMETRICAL_RAYS',segments=segments,
        terminal_energy=sum(s['energy_fraction'] for s in leaves),discarded_energy=discarded,
        scope='Straight main pipe; local planar free reflection; no branch junction, beam spreading, flaw scattering or receiver integration')
