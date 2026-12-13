/* Read-only display of saved synthetic waveforms. No acoustic recomputation. */
const ArchivedRF=(()=>{
 function drawPhysical(canvas,sample,mode,windowMode,T,pathFamily,physicalRange){
  const rf=sample.elastic_3d_rf,g=canvas.getContext('2d'),W=canvas.width,H=canvas.height,t=rf.time_us;
  const start=windowMode==='gate'?(sample.gate_bounds?.start??t[0]):t[0],end=windowMode==='gate'?(sample.gate_bounds?.end??t.at(-1)):t.at(-1);
  const range=physicalRange>0?physicalRange:(rf.display_scale_pm||100),max=range*1e-12,signed=mode==='rf',base=signed?H/2:H-45,height=signed?H/2-50:H-90;
  g.fillStyle='#071f29';g.fillRect(0,0,W,H);g.font='13px Arial';g.fillStyle='#d5e7ee';
  g.fillText(rf.corrected_display?T('RF sauvegardé · gain numérique · pm équivalents','Saved RF · numerical gain · equivalent pm'):T('RF 3D sauvegardé · brut · pm','Saved 3D RF · raw · pm')+' · '+(rf.access_surface==='BRANCH'?T('Second tube','Branch pipe'):T('Tube principal','Main pipe'))+' · '+pathFamily,18,22);
  g.fillText(start.toFixed(2)+' → '+end.toFixed(2)+' µs · '+(signed?'±':'0–')+range+' pm',35,H-16);
  const selected=rf.components_rf?.[pathFamily]||rf;
  const values=mode==='envelope'?selected.envelope_displacement_m:selected.rf_displacement_m;
  g.strokeStyle=mode==='envelope'?'#ffbf63':'#62d7fa';g.beginPath();let drawing=false;
  values.forEach((value,i)=>{if(value===null||!Number.isFinite(value)||t[i]<start||t[i]>end){drawing=false;return;}const v=mode==='rectified'?Math.abs(value):value,x=52+(W-78)*(t[i]-start)/(end-start),y=base-Math.max(signed?-1:0,Math.min(1,v/max))*height;drawing?g.lineTo(x,y):g.moveTo(x,y);drawing=true;});g.stroke();
  return {start_us:start,end_us:end,mode,display_max_pm:range};
 }
 function draw(canvas,sample,{mode='envelope',range=20,windowMode='echo',pathFamily='TOTAL',physicalRange=0,correction='RAW'}={},T=(a,b)=>a){
  if(correction==='CORRECTED'&&typeof ElasticCalibration!=='undefined')sample=ElasticCalibration.view(sample);
  if(sample?.elastic_3d_rf)return drawPhysical(canvas,sample,mode,windowMode,T,pathFamily,physicalRange);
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
 function drawBscan(canvas,samples,selected,{pathFamily='TOTAL',physicalRange=100,correction='RAW'}={},T=(a,b)=>a){
  if(correction==='CORRECTED'&&typeof ElasticCalibration!=='undefined')samples=samples.map(s=>s.calibration_analysis?.status==='NUMERICAL_ELASTIC_GAIN_APPLIED'?ElasticCalibration.view(s):{...s,elastic_3d_rf:null});
  const records=samples.filter(s=>s.elastic_3d_rf?.time_us?.length>1);
  if(!records.length)return false;
  const first=Math.min(...records.map(s=>s.elastic_3d_rf.time_us[0])),last=Math.max(...records.map(s=>s.elastic_3d_rf.time_us.at(-1)));
  const g=canvas.getContext('2d'),W=canvas.width,H=canvas.height,left=W*40/720,width=W*650/720,top=40,height=H-95;
  const range=Number.isFinite(physicalRange)&&physicalRange>0?physicalRange:100;
  g.fillStyle='#071f29';g.fillRect(0,0,W,H);g.font='13px Arial';g.fillStyle='#d5e7ee';
  g.fillText(T('B-scan RF 3D · enveloppe','3D RF B-scan · envelope')+' · '+pathFamily+' · 0–'+range+' pm',20,22);
  const nearest=(times,t)=>{let lo=0,hi=times.length-1;while(hi-lo>1){const mid=(lo+hi)>>1;if(times[mid]<t)lo=mid;else hi=mid;}return Math.abs(times[lo]-t)<=Math.abs(times[hi]-t)?lo:hi;};
  samples.forEach((sample,column)=>{
   const access=sample.access_surface||sample.elastic_3d_rf?.access_surface||'MAIN';g.fillStyle=access==='BRANCH'?'#dca460':'#65b9d5';g.fillRect(left+column*width/samples.length,top-12,width/samples.length,4);if(samples.length<40){g.font='10px Arial';g.fillText(access==='BRANCH'?'B':'M',left+(column+.5)*width/samples.length-3,top-13);}
   const rf=sample.elastic_3d_rf,part=pathFamily==='TOTAL'?rf:rf?.components_rf?.[pathFamily];
   for(let row=0;row<height;row++){
    const time=first+(last-first)*(row+.5)/height;
    let color='#283e49';
    if(part?.envelope_displacement_m&&rf.time_us[0]<=time&&time<=rf.time_us.at(-1)){
     const value=part.envelope_displacement_m[nearest(rf.time_us,time)];
     if(Number.isFinite(value)){
      const a=Math.max(0,Math.min(1,value*1e12/range));
      color='rgb('+Math.round(7+248*a)+','+Math.round(31+180*Math.sqrt(a))+','+Math.round(41+150*Math.sin(a*Math.PI))+')';
     }
    }
    g.fillStyle=color;g.fillRect(left+column*width/samples.length,top+row,width/samples.length,1);
   }
   if(column===selected){g.strokeStyle='#ffcd57';g.lineWidth=2;g.strokeRect(left+column*width/samples.length,top,width/samples.length,height);}
  });
  g.fillStyle='#d5e7ee';g.fillText(first.toFixed(2)+' → '+last.toFixed(2)+' µs · '+T('Colonnes = points enregistrés ; gris = données absentes.','Columns = recorded points; grey = unavailable data.'),20,H-15);
  return {start_us:first,end_us:last,path_family:pathFamily,display_max_pm:range};
 }
 function controls(parent,canvas,getSample,T=(a,b)=>a,context={}){
  const row=document.createElement('div');row.style.cssText='display:flex;flex-wrap:wrap;gap:12px;padding:12px 0;align-items:center';
  const make=(id,label,options,value)=>{const l=document.createElement('label');l.textContent=label+' ';const s=document.createElement('select');s.id=id;for(const [v,text] of options){const o=document.createElement('option');o.value=v;o.textContent=text;s.append(o);}s.value=value;l.append(s);row.append(l);return s;};
  const mode=make('archivedRFMode',T('A-scan','A-scan'),[['envelope',T('Enveloppe','Envelope')],['rf',T('RF signé','Signed RF')],['rectified',T('RF redressé','Rectified RF')]],'envelope');
  const correction=make('archivedRFCorrection',T('Traitement','Processing'),[['RAW',T('Brut','Raw')],['CORRECTED',T('Gain enregistré','Saved gain')]],'RAW');
  const range=make('archivedRFRange',T('Échelle','Scale'),[10,20,50,100,200,400,800].map(v=>[String(v),v+' %']),'20');
  const windowMode=make('archivedRFWindow',T('Temps','Time'),[['echo',T('Zoom sur les échos','Echo zoom')],['gate',T('Porte enregistrée','Recorded gate')]],'echo');
  const family=make('archivedRFFamily',T('Trajets (aller/retour)','Legs (transmit/receive)'),[['TOTAL','Total'],['DD','DD'],['DR','DR'],['RD','RD'],['RR','RR']],'TOTAL');
  const physicalRange=make('archivedRFPhysicalRange',T('Échelle mécanique','Mechanical scale'),[.01,.02,.05,.1,.2,.5,1,2,5,10,20,50,100,200,500,1000].map(v=>[String(v),v+' pm']),'100');let lastSample=null;
  const render=()=>{const sample=getSample(),physical=sample?.elastic_3d_rf;correction.parentElement.hidden=!physical;correction.options[1].disabled=sample?.calibration_analysis?.status!=='NUMERICAL_ELASTIC_GAIN_APPLIED';if(correction.options[1].disabled)correction.value='RAW';range.parentElement.hidden=!!physical;physicalRange.parentElement.hidden=!physical;family.parentElement.hidden=!physical?.components_rf;if(sample!==lastSample){lastSample=sample;if(physical)windowMode.value=physical.display_time_window==='ECHO'?'echo':'gate';correction.value=correction.options[1].disabled?'RAW':'CORRECTED';const saved=Number(physical?.display_scale_pm||100);physicalRange.value=Number.isFinite(saved)&&saved>0&&Array.from(physicalRange.options).some(o=>Number(o.value)===saved)?String(saved):'100';}if(!physical?.components_rf)family.value='TOTAL';const options={correction:correction.value,mode:mode.value,range:Number(range.value),windowMode:windowMode.value,pathFamily:family.value,physicalRange:Number(physicalRange.value)};const result=draw(canvas,sample,options,T);if(physical&&context.bscan){drawBscan(context.bscan,context.getSamples(),context.getIndex(),options,T);if(context.scope)context.scope.textContent=T('RF 3D calculés et sauvegardés, sans nouveau calcul ni étalonnage instrument. Carte et colonnes B-scan : ordre des points enregistrés, sans interpolation ni preuve de couverture. B-scan : enveloppe à échelle mécanique fixe ; gris = fenêtre ou famille non enregistrée.','Saved computed 3D RF, without new calculation or instrument calibration. Map and B-scan columns: recorded points, without interpolation or coverage proof. B-scan: envelope at fixed mechanical scale; grey means an unavailable time window or path family.');}return result;};
  for(const select of [mode,range,windowMode,family,physicalRange,correction])select.onchange=render;
  parent.append(row);return {render,row};
 }
 return {draw,drawBscan,controls};
})();
if(typeof module!=='undefined')module.exports=ArchivedRF;
