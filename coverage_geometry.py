"""Explicit preparation-volume audit. No acoustic coverage or acceptance claim."""
import math
import numpy as np

def tetrahedra(case):
 profiles=case.get('joint_profiles',{});meshes=profiles.get('meshes',{})
 if not all(k in meshes for k in ('root','cap')):raise ValueError('Target root/cap surfaces required')
 root=np.asarray(meshes['root']['vertices_mm'],float);cap=np.asarray(meshes['cap']['vertices_mm'],float)
 faces=np.asarray(meshes['root']['triangles'],int)
 if root.shape!=cap.shape or not np.array_equal(faces,meshes['cap']['triangles']):raise ValueError('Root/cap topology mismatch')
 prisms=np.concatenate([root[faces],cap[faces]],axis=1)
 tets=np.concatenate([prisms[:,idx,:] for idx in [(0,1,2,3),(1,2,3,4),(2,3,4,5)]])
 bases=np.transpose(tets[:,1:,:]-tets[:,:1,:],(0,2,1));vol=np.abs(np.linalg.det(bases))/6
 good=vol>1e-10
 return tets[good],bases[good],vol[good],root,cap,good


def audit(case):
 profiles=case.get('joint_profiles',{})
 if not profiles.get('meshes'):return {'status':'TARGET_VOLUME_UNDEFINED','can_claim_complete_examination':False}
 tets,bases,vol,root,cap,good=tetrahedra(case)
 centres=tets.mean(axis=1);R=case['geometry']['main_OD_mm']/2;inner=R-case['geometry']['main_thickness_mm']
 radii=np.linalg.norm(centres[:,:2],axis=1);az=np.degrees(np.arctan2(centres[:,1],centres[:,0]));plan=case['scan_plan']
 in_wall=(radii>inner)&(radii<R)
 # This is only whether target centres lie in the declared angular/axial window,
 # NOT reachability from probe poses in that window.
 in_window=(az>=plan['azimuth_start_deg'])&(az<=plan['azimuth_end_deg'])&(centres[:,2]>=plan['z_start_mm'])&(centres[:,2]<=plan['z_end_mm'])
 indications=[]
 for f in case.get('indications',[]):
  if any(f.get(k) is None for k in ('azimuth_deg','z_mm','depth_mm')):indications.append({'id':f['id'],'status':'UNLOCATED'});continue
  a=math.radians(f['azimuth_deg']);r=R-f['depth_mm'];point=np.array([r*math.cos(a),r*math.sin(a),f['z_mm']])
  weights=np.linalg.solve(bases,(np.broadcast_to(point,tets[:,0,:].shape)-tets[:,0,:])[...,None])[...,0];inside=bool(np.any((weights>=-1e-8).all(axis=1)&(weights.sum(axis=1)<=1+1e-8)))
  indications.append({'id':f['id'],'world_mm':point.tolist(),'inside_declared_loft_proxy':inside,'status':'INSIDE_PROXY' if inside else 'OUTSIDE_PROXY'})
 allv=np.concatenate([root,cap]);angles=np.degrees(np.arctan2(allv[:,1],allv[:,0]))
 return dict(schema='BYTE_NDT_TARGET_VOLUME_AUDIT_V1',status='TARGET_LOFT_PROXY_REQUIRES_APPROVAL',measured=bool(profiles.get('measured')),model='ROOT_CAP_CORRESPONDING_TRIANGLE_LOFT_PROXY',source_seed=profiles.get('seed'),tetrahedra=len(tets),proxy_volume_mm3=float(vol.sum()),
   bounding_box_mm=[allv.min(axis=0).tolist(),allv.max(axis=0).tolist()],azimuth_bounds_deg=[float(angles.min()),float(angles.max())],
   target_centres_outside_homogeneous_pipe_wall=int((~in_wall).sum()),target_centres_outside_declared_target_window=int((~in_window).sum()),
   target_window_is_not_a_probe_reachability_test=True,indications=indications,
   can_claim_complete_examination=False,coverage_calculated=False,mesh_self_intersection_checked=False,
   required_checks=['approve target volume definition','ray reachability and reflection paths','wedge footprint and opening access','scan spacing and beam sensitivity','record and execute planned poses'])
