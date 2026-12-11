'use strict';
const fs=require('fs');
const S=require('./scalar_scattering.js');
const path=require('path');const kernel=fs.readFileSync(path.join(__dirname,'scalar_scattering.js'),'utf8');if(!fs.readFileSync(path.join(__dirname,'../assets/OUVRIR_TWIN_MANUEL_FR.html'),'utf8').includes(kernel))throw Error('Audited kernel differs from deployed FR asset');
const rad=x=>x*Math.PI/180,add=(a,b)=>a.map((v,i)=>v+b[i]),mul=(a,s)=>a.map(v=>v*s),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>mul(a,1/Math.hypot(...a));
const n=[Math.cos(rad(-50)),Math.sin(rad(-50)),0],z=[0,0,1],wavelength=3240/(4*1000),entry=[200*n[0],200*n[1],-100];
const direction=add(mul(n,-Math.cos(rad(45))),mul(z,Math.sin(rad(45)))),up=add(mul(n,Math.sin(rad(45))),mul(z,Math.cos(rad(45))));
const outputs=[];
for(const resolution of [2,3,4,5])for(const depth of [10,11]){
 const center=[(200-depth)*n[0],(200-depth)*n[1],-90],frame=S.indicationFrame(-50,0,45,0),source=S.aperture(entry,direction,unit(cross(direction,up)),up,8,9,wavelength,resolution),surface=S.rectangle(center,frame.normal,frame.u,6,3,wavelength,resolution),value=S.receive(S.prepare(source,surface,wavelength)),path=Math.hypot(...center.map((v,i)=>v-entry[i]));
 outputs.push({resolution_per_wavelength:resolution,depth_mm:depth,source_points:source.points.length,surface_points:surface.points.length,complex:value,normalized_amplitude:value.amplitude/.05,geometric_round_trip_time_us:2*path/3.24});
}
const rows=[];for(const resolution of [2,3,4,5]){const a=outputs.find(q=>q.depth_mm===10&&q.resolution_per_wavelength===resolution),b=outputs.find(q=>q.depth_mm===11&&q.resolution_per_wavelength===resolution);rows.push({resolution,reference_amplitude:a.normalized_amplitude,variant_amplitude:b.normalized_amplitude,delta_db:20*Math.log10(b.normalized_amplitude/a.normalized_amplitude),delta_geometric_time_us:b.geometric_round_trip_time_us-a.geometric_round_trip_time_us});}
console.log(JSON.stringify({scope:'NUMERICAL_CONVERGENCE_ONLY_NOT_PHYSICAL_VALIDATION',case:'MF1 Az -50 Z -90, depth 10 -> 11, 6x3 mm plane, 45 degree MWB 4 MHz equivalent aperture 8x9 mm, probe Az -50 Z -100 heading 0',rows,outputs},null,2));
