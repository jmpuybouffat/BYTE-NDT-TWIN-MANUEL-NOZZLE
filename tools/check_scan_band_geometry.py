import math,numpy as np
from scan_band_geometry import inverse
for angle in (45,60,70):
 for count in range(4):
  d=10;target=[190.,0.,80.];p=inverse(target,200,20,angle,0,count);assert p['status']=='CENTRAL_RAY_CONSTRUCTED'
  vertical=[d,40-d,40+d,80-d][count]
  assert abs(p['z_mm']-(80-vertical*math.tan(math.radians(angle))))<1e-8
  assert abs(p['sound_path_mm']-vertical/math.cos(math.radians(angle)))<1e-8
for h in [-90,-45,15,65,125,180]:
 for count in range(4):
  p=inverse([190*math.cos(.4),190*math.sin(.4),90],200,20,60,h,count)
  if p['status']!='CENTRAL_RAY_CONSTRUCTED':continue
  pts=np.array(p['points_mm']);assert p['target_error_mm']<1e-5;assert abs(np.linalg.norm(pts[0,:2])-200)<1e-6
  for i,q in enumerate(pts[1:-1]):
   normal=np.r_[q[:2]/np.linalg.norm(q[:2]),0];a=q-pts[i];a/=np.linalg.norm(a);b=pts[i+2]-q
   if np.linalg.norm(b)<1e-7:continue
   b/=np.linalg.norm(b);assert np.linalg.norm(a-2*(a@normal)*normal-b)<1e-7
assert inverse([205,0,0],200,20,45,0,0)['status']=='TARGET_OUTSIDE_HOMOGENEOUS_WALL'
print('PASS 12 plane-limit skip cases; cylindrical endpoints and reflection law; exterior target guard')
import json
from scan_band_geometry import access
case=json.load(open('assets/BYTE_NDT_MANUAL_CALIBRATED_DEMO.json'));route=dict(azimuth_deg=-50,z_mm=-100,heading_deg=0)
assert access(case,route)=='NINE_POINT_FOOTPRINT_CHECK_PASSED'
case['scan_zones']=[dict(assessment='INACCESSIBLE',azimuth_start_deg=-48,azimuth_end_deg=-47.8,z_start_mm=-89,z_end_mm=-88)]
assert access(case,route)=='DECLARED_EXCLUDED_ZONE'
print('PASS excluded patch between footprint sample points is rejected by polygon overlap')

# Shared volume definition: sampled targets must lie in the declared loft proxy.
from scan_band_geometry import build
from coverage_geometry import audit
case=json.load(open('assets/BYTE_NDT_MANUAL_CALIBRATED_DEMO.json'));plan=build(case)
case['indications']=[dict(id=str(s['id']),azimuth_deg=math.degrees(math.atan2(s['target_mm'][1],s['target_mm'][0])),z_mm=s['target_mm'][2],depth_mm=200-math.hypot(*s['target_mm'][:2])) for s in plan['samples']]
assert all(x['inside_declared_loft_proxy'] for x in audit(case)['indications'])
print('PASS every sampled target lies in the shared weld-volume proxy')
