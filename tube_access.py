"""Rigid probe-access frames for two surfaces of one nozzle examination.

Weld meshes and indications remain in the original specimen frame. Only probe
poses and local cylinder coordinates change. No material/calibration is copied.
"""
import math
import numpy as np


def frame(geometry, surface='MAIN'):
    if surface not in ('MAIN','BRANCH'):
        raise ValueError('MAIN or BRANCH probe surface required')
    if surface=='MAIN':
        rotation=np.eye(3);origin=np.zeros(3);radius=geometry['main_OD_mm']/2
        thickness=geometry['main_thickness_mm'];axial_limits=[-geometry['main_length_mm']/2,geometry['main_length_mm']/2]
    else:
        angle=math.radians(geometry['axis_angle_deg']);c,s=math.cos(angle),math.sin(angle)
        # Columns are circumferential-reference direction, global Y and axis.
        rotation=np.array([[c,0,s],[0,1,0],[-s,0,c]])
        origin=np.array([0.,geometry.get('offset_mm',0.),0.]);radius=geometry['nozzle_OD_mm']/2
        thickness=geometry['nozzle_thickness_mm'];axial_limits=[0.,geometry['main_OD_mm']/2+geometry['nozzle_length_mm']]
    return dict(surface=surface,rotation=rotation,origin=origin,radius_mm=radius,thickness_mm=thickness,axial_limits_mm=axial_limits)


def to_local(points, access):
    return (np.asarray(points,float)-access['origin'])@access['rotation']


def to_world(points, access):
    return np.asarray(points,float)@access['rotation'].T+access['origin']


def pose_geometry(geometry,pose,surface='MAIN'):
    access=frame(geometry,surface);a,h=np.radians([pose['azimuth_deg'],pose['heading_deg']])
    normal=np.array([math.cos(a),math.sin(a),0.]);circ=np.array([-normal[1],normal[0],0.])
    along=np.array([0.,0.,math.cos(h)])+math.sin(h)*circ
    entry=access['radius_mm']*normal+np.array([0.,0.,pose['z_mm']])
    return dict(entry_mm=to_world(entry,access),normal=normal@access['rotation'].T,
                along=along@access['rotation'].T,circumferential=circ@access['rotation'].T,
                axial=access['rotation'][:,2],access=access)


def world_route(local_route,access):
    route=dict(local_route)
    route['points_mm']=to_world(route['points_mm'],access).tolist()
    route['entry_mm']=route['points_mm'][0]
    route['access_surface']=access['surface']
    route['pose_frame']=dict(origin_mm=access['origin'].tolist(),rotation_local_to_world=access['rotation'].tolist(),
                             axial_coordinate='DISTANCE_ALONG_SELECTED_TUBE_AXIS_MM')
    return route


def branch_access(case,route):
    """Conservative finite-barrel/contact and free-reflection guards.

    The point-ray cylinder model is valid only on its declared barrel surfaces.
    A contact buried in the main tube/weld is rejected. An inner reflection
    beyond the barrel-to-main-bore intersection, or an outer reflection buried
    in the weld, is rejected rather than treated as a fictitious free wall.
    This does not certify continuous contact between the nine footprint points.
    """
    g=case['geometry'];access=frame(g,'BRANCH');R=access['radius_mm'];a,h=np.radians([route['azimuth_deg'],route['heading_deg']]);z=route['z_mm']
    bounds=case['scan_plan'].get('access_bounds',{}).get('BRANCH',{})
    limits={**dict(azimuth_start_deg=-180.,azimuth_end_deg=180.,z_start_mm=0.,z_end_mm=access['axial_limits_mm'][1]),**bounds}
    if not limits['azimuth_start_deg']<=route['azimuth_deg']<=limits['azimuth_end_deg'] or not limits['z_start_mm']<=z<=limits['z_end_mm']:
        return 'OUTSIDE_OPERATOR_BOUNDS'
    margin=case['scan_plan'].get('margin_mm',2.);probe=case['mwb'];length=probe.get('body_length_mm',24)+2*margin;width=probe.get('body_width_mm',14)+2*margin
    main_radius=g['main_OD_mm']/2;inner=main_radius-g['main_thickness_mm']
    meshes=case.get('joint_profiles',{}).get('meshes',{})
    weld_outer=max([main_radius,*[float(np.linalg.norm(p[:2])) for mesh in meshes.values() for p in mesh['vertices_mm']]])
    for f in (-.5,0,.5):
        for side in (-.5,0,.5):
            angle=a+(f*length*math.sin(h)+side*width*math.cos(h))/R
            axial=z+f*length*math.cos(h)-side*width*math.sin(h)
            if not access['axial_limits_mm'][0]<axial<access['axial_limits_mm'][1]:return 'PIPE_END'
            p=to_world([R*math.cos(angle),R*math.sin(angle),axial],access)
            if np.linalg.norm(p[:2])<=weld_outer+margin:return 'MAIN_PIPE_OR_WELD_FOOTPRINT'
    for index,p in enumerate(route['points_mm'][1:-1],1):
        if np.linalg.norm(p[:2])<=(inner if index%2 else weld_outer)+1e-6:
            return 'REQUESTED_REFLECTION_NOT_FREE_BRANCH_BARREL'
    # Main-surface zones are never silently reinterpreted in branch coordinates.
    for zone in case.get('scan_zones',[]):
        if zone.get('access_surface','MAIN')!='BRANCH' or zone.get('assessment') not in ('INACCESSIBLE','INSUFFICIENT_CLEARANCE'):continue
        keys=('azimuth_start_deg','azimuth_end_deg','z_start_mm','z_end_mm')
        if any(not isinstance(zone.get(k),(int,float)) for k in keys):return 'DECLARED_EXCLUDED_ZONE'
        # A conservative bound encloses the rotated footprint, including its
        # edges, so a small excluded patch between the nine points is caught.
        da=math.degrees((abs(length*math.sin(h))+abs(width*math.cos(h)))/(2*R))
        dz=(abs(length*math.cos(h))+abs(width*math.sin(h)))/2
        lo,hi,zlo,zhi=[zone[k] for k in keys]
        if hi<lo:hi+=360
        for shift in (-360,0,360):
            if max(route['azimuth_deg']-da,lo+shift)<=min(route['azimuth_deg']+da,hi+shift) and max(z-dz,zlo)<=min(z+dz,zhi):return 'DECLARED_EXCLUDED_ZONE'
    return 'NINE_POINT_FOOTPRINT_CHECK_PASSED'
