/* Read-only display of saved synthetic waveforms. No acoustic recomputation. */
const ArchivedRF=(()=>{
 function drawPhysical(canvas,sample,mode,windowMode,T){
  const rf=sample.elastic_3d_rf,g=canvas.getContext('2d'),W=canvas.width,H=canvas.height,t=rf.time_us;
  const start=windowMode==='gate'?(sample.gate_bounds?.start??t[0]):t[0],end=windowMode==='gate'?(sample.gate_bounds?.end??t.at(-1)):t.at(-1);
  const range=rf.display_scale_pm||100,max=range*1e-12,signed=mode==='rf',base=signed?H/2:H-45,height=signed?H/2-50:H-90;
  g.fillStyle='#071f29';g.fillRect(0,0,W,H);g.font='13px Arial';g.fillStyle='#d5e7ee';
  g.fillText(T('RF 3D sauvegardé · pm · sans étalonnage','Saved 3D RF · pm · uncalibrated'),18,22);
  g.fillText(start.toFixed(2)+' → '+end.toFixed(2)+' µs · '+(signed?'±':'0–')+range+' pm',35,H-16);
  const values=mode==='envelope'?rf.envelope_displacement_m:rf.rf_displacement_m;
  g.strokeStyle=mode==='envelope'?'#ffbf63':'#62d7fa';g.beginPath();let drawing=false;
  values.forEach((value,i)=>{if(t[i]<start||t[i]>end)return;const v=mode==='rectified'?Math.abs(value):value,x=52+(W-78)*(t[i]-start)/(end-start),y=base-Math.max(signed?-1:0,Math.min(1,v/max))*height;drawing?g.lineTo(x,y):g.moveTo(x,y);drawing=true;});g.stroke();
  return {start_us:start,end_us:end,mode,display_max_pm:range};
 }
 function draw(canvas,sample,{mode='envelope',range=20,windowMode='echo'}={},T=(a,b)=>a){
  if(sample?.elastic_3d_rf)return drawPhysical(canvas,sample,mode,windowMode,T);
  const g=canvas.getContext('2d'),W=canvas.width,H=canvas.height,events=sample?.echo_events||[],waves=events.filter(e=>e.waveform),gain=10**((sample?.gain_db||0)/20);
  g.fillStyle='#071f29';g.fillRect(0,0,W,H);g.font='13px Arial';g.fillStyle='#d5e7ee';
  if(!sample){g.fillText(T('Choisir un point enregistré','Select a recorded point'),30,45);return;}
  if(mode!=='envelope'&&!waves.length){g.fillText(T('RF non sauvegardé dans ce point ancien. Choisir Enveloppe.','No RF saved in this legacy point. Select Envelope.'),20,50);return;}
  let start=0,end=20;
  if(windowMode==='gate'){start=sample.gate_bounds?.start??0;end=sample.gate_bounds?.end??20;}
  else if(waves.length){start=Math.min(...waves.map(e=>e.waveform.start_us));end=Math.max(...waves.map(e=>e.waveform.start_us+e.waveform.step_us*(e.waveform.rf.length-1)));}
  else if(events.length){start=Math.max(0,Math.min(...events.map(e=>e.t))-2);end=Math.max(...events.map(e=>e.t))+2;}
  const signed=mode==='rf',base=signed?H/2:H-45,height=signed?H/2-50:H-90,scale=range/100,left=52,width=W-78;
  for(const fraction of (signed?[-1,-.5,0,.5,1]:[0,.25,.5,.75,1])){const y=base-fraction*height;g.strokeStyle='#29434f';g.beginPath();g.moveTo(left,y);g.lineTo(W-26,y);g.stroke();g.fillStyle='#d5e7ee';g.fillText((fraction*range).toFixed(0)+' %',4,y+4);}
  for(let i=0;i<=4;i++){const t=start+(end-start)*i/4,x=left+width*i/4;g.fillText(t.toFixed(2),x-14,H-20);}
  g.strokeStyle=mode==='envelope'?'#ffbf63':'#62d7fa';g.lineWidth=1.5;g.beginPath();
  for(let i=0;i<=1600;i++){const t=start+(end-start)*i/1600,raw=BroadbandScattering.total(events,t,mode==='envelope'?'envelope':'rf')*gain,v=mode==='rectified'?Math.abs(raw):raw,y=base-Math.max(signed?-1:0,Math.min(1,v/scale))*height;i?g.lineTo(left+i/1600*width,y):g.moveTo(left,y);}
  g.stroke();g.fillStyle='#d5e7ee';g.fillText(T('Signal calculé sauvegardé · gain enregistré ','Saved computed signal · recorded gain ')+(sample.gain_db||0)+' dB · µs',20,22);
  return {start_us:start,end_us:end,mode,display_max_percent:range};
 }
 function controls(parent,canvas,getSample,T=(a,b)=>a){
  const row=document.createElement('div');row.style.cssText='display:flex;flex-wrap:wrap;gap:12px;padding:12px 0;align-items:center';
  const make=(id,label,options,value)=>{const l=document.createElement('label');l.textContent=label+' ';const s=document.createElement('select');s.id=id;for(const [v,text] of options){const o=document.createElement('option');o.value=v;o.textContent=text;s.append(o);}s.value=value;l.append(s);row.append(l);return s;};
  const mode=make('archivedRFMode',T('A-scan','A-scan'),[['envelope',T('Enveloppe','Envelope')],['rf',T('RF signé','Signed RF')],['rectified',T('RF redressé','Rectified RF')]],'envelope');
  const range=make('archivedRFRange',T('Échelle','Scale'),[10,20,50,100,200,400,800].map(v=>[String(v),v+' %']),'20');
  const windowMode=make('archivedRFWindow',T('Temps','Time'),[['echo',T('Zoom sur les échos','Echo zoom')],['gate',T('Porte enregistrée','Recorded gate')]],'echo');
  const render=()=>{range.parentElement.hidden=!!getSample()?.elastic_3d_rf;return draw(canvas,getSample(),{mode:mode.value,range:Number(range.value),windowMode:windowMode.value},T);};
  for(const select of [mode,range,windowMode])select.onchange=render;
  parent.append(row);return {render,row};
 }
 return {draw,controls};
})();
if(typeof module!=='undefined')module.exports=ArchivedRF;
