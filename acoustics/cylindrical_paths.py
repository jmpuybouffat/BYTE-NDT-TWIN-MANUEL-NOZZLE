"""Meridional elastic ray branches in a homogeneous cylindrical pipe wall.
No branch-pipe intersection, flaw scattering, wedge, or RF reception yet.
Coordinates (radius_mm, axial_z_mm); direction components in the same frame.
"""
import math
from elastic_interface import solve


def trace(solid, outer_radius_mm, thickness_mm, entry_z_mm, angle_deg,
          mode='SV', max_reflections=2, min_energy=1e-10):
    if not (math.isfinite(outer_radius_mm) and math.isfinite(thickness_mm)
            and 0 < thickness_mm < outer_radius_mm):
        raise ValueError('Require 0 < thickness < outer radius')
    if not math.isfinite(entry_z_mm):
        raise ValueError('Finite entry coordinate required')
    if mode not in ('P', 'SV', 'SH') or not 0 <= angle_deg < 90:
        raise ValueError('Invalid incident mode or angle')
    if not isinstance(max_reflections, int) or not 0 <= max_reflections <= 12:
        raise ValueError('Reflection limit must be integer in [0,12]')
    if not math.isfinite(min_energy) or not 0 <= min_energy < 1:
        raise ValueError('Energy threshold must be in [0,1)')
    inner = outer_radius_mm-thickness_mm
    initial_direction = (-math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg)))
    pending = [dict(position=(outer_radius_mm, entry_z_mm), direction=initial_direction,
                    mode=mode, energy_fraction=1., time_us=0., length_mm=0., history=[], depth=0)]
    segments = []
    discarded = 0.
    leaves = []
    while pending:
        state = pending.pop()
        dr, dz = state['direction']
        destination = inner if dr < 0 else outer_radius_mm
        distance = (destination-state['position'][0])/dr
        end = (destination, state['position'][1]+distance*dz)
        duration = distance*1000/solid.speed(state['mode'])
        segment = dict(start_mm=state['position'], end_mm=end, mode=state['mode'],
                       energy_fraction=state['energy_fraction'], length_mm=distance,
                       start_time_us=state['time_us'], end_time_us=state['time_us']+duration,
                       history=state['history'])
        segments.append(segment)
        if state['depth'] == max_reflections:
            leaves.append(segment)
            continue
        incidence = math.degrees(math.atan2(abs(dz), abs(dr)))
        coefficients = solve(solid, state['mode'], incidence)['channels']
        for name, response in coefficients.items():
            child_mode = name[2:]
            energy = state['energy_fraction']*response['energy_fraction']
            # Evanescent fields remain in the interface calculation, not ray branches.
            if response['evanescent'] or energy <= min_energy:
                discarded += max(0., energy)
                continue
            tangential = dz*solid.speed(child_mode)/solid.speed(state['mode'])
            normal = math.sqrt(max(0., 1-tangential*tangential)) * (-1 if dr > 0 else 1)
            pending.append(dict(position=end, direction=(normal,tangential), mode=child_mode,
                energy_fraction=energy, time_us=segment['end_time_us'],
                length_mm=state['length_mm']+distance, depth=state['depth']+1,
                history=state['history']+[dict(surface='inner' if dr < 0 else 'outer',
                    incident_mode=state['mode'], outgoing_mode=child_mode,
                    incidence_deg=incidence, coefficient=response)]))
    return dict(model='MERIDIONAL_PIPE_ELASTIC_RAYS', segments=segments, terminal_segments=leaves,
                terminal_energy=sum(s['energy_fraction'] for s in leaves),
                discarded_energy=discarded, scope='Main pipe only; no nozzle-junction scattering or received signal')
