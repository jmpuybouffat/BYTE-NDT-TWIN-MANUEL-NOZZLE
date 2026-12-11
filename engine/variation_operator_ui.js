/* Explicitly resume a compatible recorded pose, then compare one flaw parameter. */
(function(){
 const point=document.getElementById('reviewPoint'),actions=document.createElement('div'),message=document.createElement('p');actions.style.padding='10px 0';message.id='variationPoseMessage';point.after(actions,message);
 function compatible(sample){
  const saved=sample.examination_context?.examination_snapshot;
  if(!saved||!sample.indication_snapshot)return false;
  const same=(a,b)=>NozzleJournal.canonical(a)===NozzleJournal.canonical(b);
  return same(saved.geometry,C.geometry)&&same(saved.joint,C.joint)&&same(saved.material,C.material)&&same(sample.probe,C.mwb)&&same(sample.indication_snapshot,C.indications)&&same(saved.acoustic_signal||{mode:'LEGACY_MONOCHROMATIC'},C.acoustic_signal||{mode:'LEGACY_MONOCHROMATIC'});
 }
 async function prepare(index){
  const sample=samples[index];if(!sample||!compatible(sample))throw Error(T('Le cas, la sonde, les indications ou le modèle ont changé. Reprendre le dossier de référence avant de comparer.','Case, probe, flaws or model changed. Resume the reference dossier before comparing.'));
  if(livingEdit.reference)throw Error(T('Une référence est déjà figée. Restaurer cette référence ou démarrer explicitement une nouvelle comparaison à l’étape 3.','A reference is already frozen. Restore it or explicitly start a new comparison in step 3.'));
  stopAll();document.getElementById('fieldView').value='scattered';
  const result=await BYTE_NDT.manualExam.setPose({azimuth_deg:sample.azimuth_deg,z_mm:sample.z_mm,heading_deg:sample.heading_deg});if(!result.accepted)throw Error('POSE_REJECTED');
  document.getElementById('gate').value=sample.gate;
  await BYTE_NDT.manualExam.setInstrument({gain_db:sample.gain_db,gate:livingClone(sample.gate_bounds)});
  point.value=String(index);drawRecordedReview();BYTE_NDT.manualWorkflow.show('flaws');document.getElementById('instructor').checked=true;draw();
  document.getElementById('livingFreeze').click();if(!livingEdit.reference)throw Error(document.getElementById('livingMessage').textContent);
  document.getElementById('livingMessage').textContent=T('Référence figée depuis le point ','Reference frozen from point ')+(index+1)+' · Az '+sample.azimuth_deg+'° · Z '+sample.z_mm+' mm. '+T('Modifier un seul paramètre puis appliquer.','Change one parameter, then apply.');
  return index;
 }
 const button=(id,fr,en,fn)=>{const b=document.createElement('button');b.id=id;b.textContent=T(fr,en);b.style.marginRight='8px';b.onclick=async()=>{b.disabled=true;message.textContent=T('Préparation de la comparaison…','Preparing comparison…');try{await fn();message.textContent='';}catch(e){message.textContent=e.message;}finally{b.disabled=false;}};actions.append(b);};
 button('compareSelectedPose','Comparer à la pose de ce point','Compare at this point pose',()=>prepare(Number(point.value)));
 button('compareRecordedMaximum','Comparer au maximum des points enregistrés','Compare at recorded-point maximum',()=>{
  let best=-1,amplitude=-1;
  samples.forEach((s,i)=>{if(!compatible(s))return;const gate=s.gate_bounds;const peak=Math.max(0,...(s.echo_events||[]).filter(e=>gate&&e.t>=gate.start&&e.t<=gate.end&&e.amp>=gate.threshold).map(e=>e.amp));if(peak>amplitude){best=i;amplitude=peak;}});
  if(best<0||amplitude<=0)throw Error(T('Aucun point compatible avec écho dans la porte.','No compatible point with a gated echo.'));
  return prepare(best);
 });
 const pair=document.createElement('canvas');pair.id='variationRFComparison';pair.width=720;pair.height=300;pair.style.width='100%';
 const label=document.createElement('label');label.textContent=T('Comparaison A-scan : ','A-scan comparison: ');const mode=document.createElement('select');mode.id='variationRFMode';for(const [v,fr,en] of [['envelope','Enveloppes','Envelopes'],['rf','RF signés','Signed RF']]){const o=document.createElement('option');o.value=v;o.textContent=T(fr,en);mode.append(o);}label.append(mode);
 const holder=document.getElementById('livingControls');holder.insertBefore(label,document.getElementById('livingPreview'));holder.insertBefore(pair,document.getElementById('livingPreview'));
 function paint(){
  const g=pair.getContext('2d');g.fillStyle='#071f29';g.fillRect(0,0,720,300);g.font='13px Arial';g.fillStyle='#d5e7ee';g.fillText(T('Gris : référence · orange : variante · même pose et réglages','Grey: reference · orange: variant · same pose and settings'),20,22);
  const ref=livingEdit.reference,state=scatteringState();if(!ref){g.fillText(T('Figer une référence pour comparer les A-scans.','Freeze a reference to compare A-scans.'),25,65);return;}
  if(livingExamKey()!==ref.exam_key){g.fillText(T('Réglages modifiés : restaurer la référence.','Settings changed: restore the reference.'),25,65);return;}
  if(state.pending||state.preview||state.error){g.fillText(state.error||T('Recalcul affiné en cours…','Refined recalculation in progress…'),25,65);return;}
  const all=[...ref.events,...state.events],waves=all.filter(e=>e.waveform);if(!waves.length){g.fillText(T('RF large bande non disponible pour ce modèle.','Broadband RF unavailable for this model.'),25,65);return;}
  const start=Math.min(...waves.map(e=>e.waveform.start_us)),end=Math.max(...waves.map(e=>e.waveform.start_us+e.waveform.step_us*(e.waveform.rf.length-1))),gain=10**(ref.inputs.gain_db/20),signed=mode.value==='rf',base=signed?150:255,height=signed?100:195;
  // One common scale for both curves; no separate normalization.
  const scale=Math.max(.2,...all.map(e=>e.amp*gain))*1.05;
  for(const [events,color] of [[ref.events,'#bbc7cf'],[state.events,'#ffb347']]){g.strokeStyle=color;g.beginPath();for(let i=0;i<=1300;i++){const t=start+(end-start)*i/1300,v=BroadbandScattering.total(events,t,mode.value)*gain,y=base-Math.max(signed?-1:0,Math.min(1,v/scale))*height;i?g.lineTo(45+i/2,y):g.moveTo(45+i/2,y);}g.stroke();}
  g.fillStyle='#d5e7ee';g.fillText(start.toFixed(2)+' → '+end.toFixed(2)+' µs · '+T('échelle commune ','common scale ')+(100*scale).toFixed(1)+' %',40,285);
 }
 const previous=drawLivingEditor;drawLivingEditor=function(){previous();paint();};mode.onchange=paint;paint();
 BYTE_NDT.manualExam.compareRecordedPose=prepare;
})();
