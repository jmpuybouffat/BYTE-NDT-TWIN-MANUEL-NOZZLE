"""Inverse central-ray scan-band construction on a homogeneous cylinder.
Geometric planning only: no amplitude, aperture coverage or acceptance claim.
All coordinates mm, angles degrees. Skip convention: two legs per full skip.
"""
import math
import numpy as np


def _next_hit(p,v,radius):
 a=float(v[0]**2+v[1]**2)
 if a<1e-16:return None
 b=2*float(p[0]*v[0]+p[1]*v[1]);c=float(p[0]**2+p[1]**2-radius**2);disc=b*b-4*a*c
 if disc< -1e-8:return None
 roots=[(-b-sign*math.sqrt(max(0,disc)))/(2*a) for sign in [1,-1]]
 positive=[x for x in roots if x>1e-7]
 return min(positive) if positive else None


def inverse(target,outer,thickness,angle_deg,heading_deg,reflections,*,allow_external_target=False):
 """Return OD entry pose and reflected central ray ending at target.

 The cylinder is rotationally and axially invariant. Trace at an arbitrary OD
 entry, then rotate/translate the whole path so its last point is the target.
 Footprint, branch opening and actual welded volume visibility are NOT checked.
 """
 if not(0<thickness<outer and 0<=angle_deg<90 and isinstance(reflections,int) and 0<=reflections<=3):raise ValueError('Invalid geometry/angle/reflection count')
 target=np.asarray(target,float);r=math.hypot(*target[:2]);inner=outer-thickness
 if not inner-1e-6<=r or (not allow_external_target and r>outer+1e-6):return {'status':'TARGET_OUTSIDE_HOMOGENEOUS_WALL'}
 angle,heading=map(math.radians,[angle_deg,heading_deg]);p=np.array([outer,0.,0.]);v=np.array([-math.cos(angle),math.sin(angle)*math.sin(heading),math.sin(angle)*math.cos(heading)]);points=[p.copy()];lengths=[]
 for bounce in range(reflections):
  boundary=inner if bounce%2==0 else outer;travel=_next_hit(p,v,boundary)
  if travel is None:return {'status':'NO_REQUESTED_WALL_INTERSECTION'}
  p=p+travel*v;points.append(p.copy());lengths.append(travel);normal=np.array([p[0],p[1],0.])/boundary;v=v-2*float(v@normal)*normal
 boundary=inner if reflections%2==0 else outer;limit=_next_hit(p,v,boundary)
 if abs(math.hypot(*p[:2])-r)<1e-6:travel=0.
 else:travel=_next_hit(p,v,r)
 if travel is None or (not allow_external_target and (limit is None or travel>limit+1e-5)):return {'status':'TARGET_NOT_ON_REQUESTED_LEG'}
 p=p+travel*v;points.append(p.copy());lengths.append(travel)
 az=math.atan2(target[1],target[0])-math.atan2(p[1],p[0]);co,si=math.cos(az),math.sin(az);rotation=np.array([[co,-si,0],[si,co,0],[0,0,1.]])
 world=np.array(points)@rotation.T;world[:,2]+=target[2]-world[-1,2]
 assert np.linalg.norm(world[-1]-target)<1e-5
 return dict(status='CENTRAL_RAY_CONSTRUCTED',entry_mm=world[0].tolist(),azimuth_deg=math.degrees(math.atan2(world[0,1],world[0,0])),z_mm=float(world[0,2]),heading_deg=heading_deg,angle_deg=angle_deg,reflections=reflections,legs=reflections+1,points_mm=world.tolist(),sound_path_mm=float(sum(lengths)),target_error_mm=float(np.linalg.norm(world[-1]-target)),access_checked=False,amplitude_checked=False)


def build(case,angles=(45,60,70),reflections=(0,1,3),access_surface='MAIN'):
 """Sample the explicit root/cap loft; construct both-sided inverse paths.
 Dense samples and their gaps are evidence for planning, not volume proof.
 """
 if not case.get('joint_profiles',{}).get('meshes'):raise ValueError('Définir les surfaces racine/couronne du volume cible avant le calcul / Define target root/cap surfaces before calculation')
 from tube_access import frame,to_local,world_route,branch_access
 selected_access=frame(case['geometry'],access_surface)
 domain=None
 if access_surface=='BRANCH':
  from nozzle_domain import Domain
  domain=Domain(case)
 meshes=case['joint_profiles']['meshes'];root=np.array(meshes['root']['vertices_mm']);cap=np.array(meshes['cap']['vertices_mm']);R=selected_access['radius_mm'];wall=selected_access['thickness_mm']
 if root.shape!=cap.shape or len(root)%5:raise ValueError('Corresponding 5-column root/cap surfaces required')
 rings=len(root)//5;root=root.reshape(rings,5,3);cap=cap.reshape(rings,5,3)
 from coverage_geometry import tetrahedra
 tets,bases,vol,_,_,good=tetrahedra(case)
 faces_count=len(meshes['root']['triangles']);kept=np.flatnonzero(good)
 samples=[]
 for index,tet in enumerate(tets):
  original=int(kept[index]);face=original%faces_count;layer=original//faces_count
  ring=face//8;width=(face%8)//2
  before=to_local(root[ring,2],selected_access);after=to_local(root[ring+1,2],selected_access)
  a0=math.atan2(before[1],before[0]);a1=math.atan2(after[1],after[0]);du=R*math.atan2(math.sin(a1-a0),math.cos(a1-a0));dz=after[2]-before[2]
  h=math.degrees(math.atan2(-dz,du))
  samples.append(dict(id=index,target_mm=tet.mean(axis=0).tolist(),profile_ring=ring,width_cell=width,depth_fraction=(layer+1)/4,heading_deg=h,tetrahedron_volume_mm3=float(vol[index]),band_line_id=str(width)+'_'+str(face%2)+'_'+str(layer)))
 configs=[]
 for angle in angles:
  for count in reflections:
   for side in [0,1]:
    routes=[];unreachable=[]
    for sample in samples:
     h=(sample['heading_deg']+side*180+180)%360-180;r=inverse(to_local(sample['target_mm'],selected_access),R,wall,angle,h,count,allow_external_target=access_surface=='BRANCH')
     if r['status']=='CENTRAL_RAY_CONSTRUCTED':
      r=world_route(r,selected_access)
      check=access(case,r) if access_surface=='MAIN' else branch_access(case,r)
      if domain is not None and check=='NINE_POINT_FOOTPRINT_CHECK_PASSED' and not domain.geometric_route_valid(r):check='RAY_LEAVES_DECLARED_MATERIAL_OR_REFLECTION_NOT_FREE'
      routes.append({'target_id':sample['id'],**r,'access_status':check})
     else:unreachable.append({'target_id':sample['id'],'reason':r['status']})
    configs.append(dict(angle_deg=angle,mode='T',reflections=count,legs=count+1,side=side,routes=routes,unreachable=unreachable))
 usable={r['target_id'] for cfg in configs for r in cfg['routes'] if r['access_status']=='NINE_POINT_FOOTPRINT_CHECK_PASSED'}
 reached={r['target_id'] for cfg in configs for r in cfg['routes']};missing=[s['id'] for s in samples if s['id'] not in reached]
 return dict(schema='BYTE_NDT_CYLINDER_SCAN_BAND_DRAFT_V1',status='GEOMETRIC_DRAFT_ACCESS_AND_SAMPLING_PENDING',access_surface=access_surface,pose_frame=dict(origin_mm=selected_access['origin'].tolist(),rotation_local_to_world=selected_access['rotation'].tolist()),source_geometry=case['geometry'],target_model='ROOT_CAP_TETRAHEDRON_CENTRES',target_measured=case['joint_profiles'].get('measured',False),samples=samples,configurations=configs,sampled_targets=len(samples),targets_with_geometric_ray=len(reached),sampled_targets_without_ray=missing,sampled_targets_with_accessible_ray=len(usable),sampled_targets_without_accessible_ray=[s['id'] for s in samples if s['id'] not in usable],footprint_model='NINE_POINT_RECTANGLE_WITH_DECLARED_ZONES_NOT_CONTINUOUS_CONTACT',footprint_dimensions_assumed=not all(k in case['mwb'] for k in ['body_length_mm','body_width_mm']),complete_volume_coverage_proven=False,access_checked=True,beam_overlap_checked=False,acoustic_double_skip_supported=True,acoustic_double_skip_scope='SELECTED_DIRECT_PLUS_THREE_REFLECTION_FAMILY_SELECTED_ACCESS_WITH_MATERIAL_VISIBILITY_NO_OTHER_FAMILIES',skip_convention='1 skip=2 legs/1 reflection;2 skips=4 legs/3 reflections; outgoing path only')


def access(case,route):
 """Same nine-point rectangular footprint guard as the browser for the main OD.
 This is a conservative preparation guard, not a contact-pressure model.
 """
 g=case['geometry'];plan=case['scan_plan'];R=g['main_OD_mm']/2;a=route['azimuth_deg'];z=route['z_mm'];h=math.radians(route['heading_deg'])
 if not plan['azimuth_start_deg']<=a<=plan['azimuth_end_deg'] or not plan['z_start_mm']<=z<=plan['z_end_mm']:return 'OUTSIDE_OPERATOR_BOUNDS'
 margin=plan.get('margin_mm',2);probe=case['mwb'];length=probe.get('body_length_mm',24)+2*margin;width=probe.get('body_width_mm',14)+2*margin
 polygon=[]
 for f,side in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]:polygon.append(np.array([R*math.radians(a)+f*length*math.sin(h)+side*width*math.cos(h),z+f*length*math.cos(h)-side*width*math.sin(h)]))
 for zone in case.get('scan_zones',[]):
  if zone.get('assessment') not in ('INACCESSIBLE','INSUFFICIENT_CLEARANCE'):continue
  vals=[zone.get(k) for k in ['azimuth_start_deg','azimuth_end_deg','z_start_mm','z_end_mm']]
  if any(v is None for v in vals):return 'DECLARED_EXCLUDED_ZONE'
  lo,hi,zlo,zhi=vals
  if zlo>zhi:return 'DECLARED_EXCLUDED_ZONE'
  if abs(hi-lo)>=360:lo,hi=a-180,a+180
  if hi<lo:hi+=360
  base=round((a-(lo+hi)/2)/360)
  for shift in range(base-1,base+2):
   left,right=R*math.radians(lo+shift*360),R*math.radians(hi+shift*360);rect=np.array([[left,zlo],[right,zlo],[right,zhi],[left,zhi]])
   axes=[np.array([1.,0.]),np.array([0.,1.])]
   for i in [0,1]:
    v=polygon[i+1]-polygon[i];axes.append(np.array([-v[1],v[0]]))
   if all(not(max(float(p@axis) for p in polygon)<float(np.min(rect@axis)) or float(np.max(rect@axis))<min(float(p@axis) for p in polygon)) for axis in axes):return 'DECLARED_EXCLUDED_ZONE'
 alpha=math.radians(g['axis_angle_deg']);axis=np.array([math.sin(alpha),0,math.cos(alpha)]);origin=np.array([0,g.get('offset_mm',0),0]);joint=case['joint'];clear=g['nozzle_OD_mm']/2+joint['gap_mm']+max(g['main_thickness_mm']-joint['land_mm'],0)*math.tan(math.radians(joint['bevel_deg']))
 for f in [-.5,0,.5]:
  for side in [-.5,0,.5]:
   arc=R*math.radians(a)+f*length*math.sin(h)+side*width*math.cos(h);zz=z+f*length*math.cos(h)-side*width*math.sin(h);az=arc/R
   if abs(zz)>g['main_length_mm']/2:return 'PIPE_END'
   p=np.array([R*math.cos(az),R*math.sin(az),zz]);v=p-origin;perp=v-axis*float(v@axis)
   if float(p[:2]@axis[:2])>.05*R and np.linalg.norm(perp)<clear:return 'NOZZLE_OR_WELD_FOOTPRINT'
   for zone in case.get('scan_zones',[]):
    if zone.get('assessment') not in ('INACCESSIBLE','INSUFFICIENT_CLEARANCE'):continue
    vals=[zone.get(k) for k in ['azimuth_start_deg','azimuth_end_deg','z_start_mm','z_end_mm']]
    if any(v is None for v in vals):return 'DECLARED_EXCLUDED_ZONE'
    lo,hi,zlo,zhi=vals
    if lo<=math.degrees(az)<=hi and zlo<=zz<=zhi:return 'DECLARED_EXCLUDED_ZONE'
 return 'NINE_POINT_FOOTPRINT_CHECK_PASSED'
