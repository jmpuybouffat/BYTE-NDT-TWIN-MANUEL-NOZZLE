/* Selected direct SDH reference, same broadband scalar kernel as nozzle RF. */
function computeBroadbandSDH(S,B,input,id){
 if(input.reflections_before_target)throw Error('Broadband SDH: direct path only');
 const h=input.holes.find(h=>h.id===id);if(!h)throw Error('Unknown SDH');
 const validated=computeBlockAcoustic(S,{...input,holes:[h],field:false,resolution:3,block_geometry:{length_mm:input.length_mm,thickness_mm:input.thickness_mm,width_mm:input.width_mm,holes:input.holes}});
 const v=input.velocity_m_s,f=input.frequency_MHz,lambda=v/(1000*f),a=input.angle_deg*Math.PI/180,r=h.diameter_mm/2,res=3;
 const width=input.probe_snapshot?.active_width_mm||8,height=input.probe_snapshot?.active_height_mm||9;
 const source=S.aperture([input.x_mm,0,0],[Math.sin(a),0,Math.cos(a)],[Math.cos(a),0,-Math.sin(a)],[0,1,0],width,height,lambda,res);
 const nt=Math.ceil(2*Math.PI*r*res/lambda),ny=Math.ceil(h.length_mm*res/lambda),points=[];
 for(let i=0;i<nt;i++){const t=2*Math.PI*(i+.5)/nt,n=[Math.sin(t),0,Math.cos(t)];for(let j=0;j<ny;j++)points.push({p:[h.x_mm+r*n[0],((j+.5)/ny-.5)*h.length_mm,h.depth_mm+r*n[2]],n,area:2*Math.PI*r*h.length_mm/(nt*ny),twoSided:false});}
 const waveform=B.calculate(source,{points},v/1000,f);if(!waveform)throw Error('No illuminated SDH surface');
 return {...validated.events[0],width_mm:width,height_mm:height,model:waveform.model,raw_amplitude:waveform.peak_amplitude*.05,amplitude_percent:waveform.peak_amplitude*100,
  waveform,time_us:waveform.peak_time_us,time_basis:'COMPUTED_ENVELOPE_PEAK',boundary_model:'DIRECT_NO_WALL_BOUNCES',
  amplitude_basis:'UNIT_ANALYTIC_EXCITATION_BROADBAND'};
}
if(typeof module!=='undefined')module.exports=computeBroadbandSDH;
