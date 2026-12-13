const assert=require('assert'),fs=require('fs'),V=require('../engine/scan_band_view.js');
const d=JSON.parse(fs.readFileSync('assets/BYTE_NDT_WELD_GUIDANCE_DEMO.json','utf8')),p=d.manual_scan_band_plan,id=d.manual_scan_band_view.target_id,m=V.model(p,0,id),r=m.route;
assert(r&&r.access_status==='NINE_POINT_FOOTPRINT_CHECK_PASSED');
assert(Math.hypot(...r.points_mm.at(-1).map((x,i)=>x-m.target[i]))<1e-8);
const f=d.indications[0],rad=f.azimuth_deg*Math.PI/180,R=d.geometry.main_OD_mm/2,expected=[(R-f.depth_mm)*Math.cos(rad),(R-f.depth_mm)*Math.sin(rad),f.z_mm];assert(Math.hypot(...expected.map((x,i)=>x-m.target[i]))<1e-8);
const pose={azimuth_deg:r.azimuth_deg,z_mm:r.z_mm,heading_deg:r.heading_deg};assert(V.deviation(m,pose).surface_distance_mm<1e-10);
assert(Math.abs(V.deviation(m,{...pose,z_mm:pose.z_mm+.5}).surface_distance_mm-.5)<1e-10);
assert(Math.abs(V.deviation(m,{...pose,azimuth_deg:pose.azimuth_deg+1}).surface_distance_mm-R*Math.PI/180)<1e-10);
assert(Math.abs(V.deviation(m,{...pose,heading_deg:pose.heading_deg+360}).heading_error_deg)<1e-10);
assert(V.nearest(m,pose).distance<1e-10);
assert.strictEqual(p.complete_volume_coverage_proven,false);
// Numerical tetrahedron IDs interleave width/depth rows. Navigation must
// follow the weld profile, then reverse direction on the neighbouring row.
const navigation={plan:{samples:[
 {id:0,band_line_id:'A',profile_ring:0},{id:1,band_line_id:'B',profile_ring:0},
 {id:2,band_line_id:'A',profile_ring:1},{id:3,band_line_id:'B',profile_ring:1},
 {id:4,band_line_id:'A',profile_ring:2},{id:5,band_line_id:'B',profile_ring:2},
 {id:6,band_line_id:'A',profile_ring:3}
]},c:{routes:[5,0,3,6,2,1,4].map(target_id=>({target_id,access_status:target_id===6?'REJECTED':'NINE_POINT_FOOTPRINT_CHECK_PASSED'}))}};
assert.deepStrictEqual(V.orderedRoutes(navigation).map(r=>r.target_id),[0,2,4,5,3,1]);
const before=JSON.stringify(navigation);V.orderedRoutes(navigation);assert.strictEqual(JSON.stringify(navigation),before);
console.log('PASS model target/route registration, cylindrical offsets, heading wrap and explicit unproven coverage');
