/* Two probe-surface frames, one unchanged specimen/weld coordinate system. */
(function(root){
 const rad=x=>x*Math.PI/180,dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),add=(a,b)=>a.map((v,i)=>v+b[i]),mul=(a,k)=>a.map(v=>v*k);
 function frame(g,surface='MAIN'){if(!['MAIN','BRANCH'].includes(surface))throw Error('UNKNOWN_ACCESS_SURFACE');const a=rad(g.axis_angle_deg),c=Math.cos(a),s=Math.sin(a);return surface==='MAIN'?{surface,R:g.main_OD_mm/2,wall:g.main_thickness_mm,origin:[0,0,0],axes:[[1,0,0],[0,1,0],[0,0,1]],limits:[-g.main_length_mm/2,g.main_length_mm/2]}:{surface,R:g.nozzle_OD_mm/2,wall:g.nozzle_thickness_mm,origin:[0,g.offset_mm||0,0],axes:[[c,0,-s],[0,1,0],[s,0,c]],limits:[0,g.main_OD_mm/2+g.nozzle_length_mm]};}
 const world=(p,f)=>add(f.origin,[0,1,2].map(i=>f.axes.reduce((s,a,j)=>s+a[i]*p[j],0)));
 const vector=(p,f)=>[0,1,2].map(i=>f.axes.reduce((s,a,j)=>s+a[i]*p[j],0));
 const local=(p,f)=>f.axes.map(a=>dot(p.map((v,i)=>v-f.origin[i]),a));
 function pose(g,p,surface='MAIN',offset=0){const f=frame(g,surface),a=rad(p.azimuth_deg),h=rad(p.heading_deg||0),n=[Math.cos(a),Math.sin(a),0],circ=[-n[1],n[0],0],along=add([0,0,Math.cos(h)],mul(circ,Math.sin(h)));return {entry:world([(f.R+offset)*n[0],(f.R+offset)*n[1],p.z_mm],f),normal:vector(n,f),circ:vector(circ,f),along:vector(along,f),axial:f.axes[2],frame:f};}
 function bounds(C,surface='MAIN'){if(surface==='MAIN')return C.scan_plan;const f=frame(C.geometry,surface);return {...C.scan_plan,azimuth_start_deg:-180,azimuth_end_deg:180,z_start_mm:f.limits[0],z_end_mm:f.limits[1],...(C.scan_plan.access_bounds?.BRANCH||{})};}
 function footprint(C,p){const f=frame(C.geometry,'BRANCH'),b=bounds(C,'BRANCH'),a=rad(p.azimuth_deg),h=rad(p.heading_deg),margin=C.scan_plan.margin_mm??2,length=(C.mwb.body_length_mm||24)+2*margin,width=(C.mwb.body_width_mm||14)+2*margin;
  if(p.azimuth_deg<b.azimuth_start_deg||p.azimuth_deg>b.azimuth_end_deg||p.z_mm<b.z_start_mm||p.z_mm>b.z_end_mm)return {allowed:false,reason:'SCAN_LIMIT'};
  const vertices=Object.values(C.joint_profiles?.meshes||{}).flatMap(m=>m.vertices_mm),limit=Math.max(C.geometry.main_OD_mm/2,...vertices.map(p=>Math.hypot(p[0],p[1])))+margin;
  for(const x of [-.5,0,.5])for(const y of [-.5,0,.5]){const angle=a+(x*length*Math.sin(h)+y*width*Math.cos(h))/f.R,z=p.z_mm+x*length*Math.cos(h)-y*width*Math.sin(h);if(z<=f.limits[0]||z>=f.limits[1])return {allowed:false,reason:'PIPE_END'};const q=world([f.R*Math.cos(angle),f.R*Math.sin(angle),z],f);if(Math.hypot(q[0],q[1])<=limit)return {allowed:false,reason:'MAIN_PIPE_OR_WELD_FOOTPRINT'};}
  const da=(Math.abs(length*Math.sin(h))+Math.abs(width*Math.cos(h)))/2/f.R*180/Math.PI,dz=(Math.abs(length*Math.cos(h))+Math.abs(width*Math.sin(h)))/2;
  for(const zone of C.scan_zones||[]){if(zone.access_surface!=='BRANCH'||!['INACCESSIBLE','INSUFFICIENT_CLEARANCE'].includes(zone.assessment))continue;let [lo,hi,zlo,zhi]=['azimuth_start_deg','azimuth_end_deg','z_start_mm','z_end_mm'].map(k=>zone[k]);if(![lo,hi,zlo,zhi].every(Number.isFinite))return {allowed:false,reason:'DECLARED_EXCLUDED_ZONE'};if(hi<lo)hi+=360;for(const shift of [-360,0,360])if(Math.max(p.azimuth_deg-da,lo+shift)<=Math.min(p.azimuth_deg+da,hi+shift)&&Math.max(p.z_mm-dz,zlo)<=Math.min(p.z_mm+dz,zhi))return {allowed:false,reason:'DECLARED_EXCLUDED_ZONE'};}
  return {allowed:true,reason:'NINE_POINT_FOOTPRINT_CHECK_PASSED'};
 }
 function wrapAzimuth(a,b){if(b.azimuth_end_deg-b.azimuth_start_deg<360-1e-8||(a>=b.azimuth_start_deg&&a<b.azimuth_end_deg))return a;const lo=b.azimuth_start_deg;return lo+((a-lo)%360+360)%360;}
 function worldPose(g,p,surface='MAIN'){const q=pose(g,p,surface);return {entry_mm:q.entry,normal:q.normal,along:q.along,circumferential:q.circ,axial:q.axial};}
 const api={frame,world,local,vector,pose,worldPose,bounds,footprint,wrapAzimuth};root.TubeAccess=api;if(typeof module!=='undefined')module.exports=api;
})(typeof window==='undefined'?globalThis:window);
