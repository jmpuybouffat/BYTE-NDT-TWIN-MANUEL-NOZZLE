/* Comparisons use saved mechanical 3D RF only; no scalar substitution. */
(function(){
 const clone=v=>JSON.parse(JSON.stringify(v)),same=(a,b)=>NozzleJournal.canonical(a)===NozzleJournal.canonical(b);
 const ids=['livingFreeze','livingApply','livingRestore','livingNewSeries','compareSelectedPose','compareRecordedMaximum'];
 const original=new Map(ids.map(id=>[id,document.getElementById(id).onclick]));
 const message=document.getElementById('livingMessage'),output=document.getElementById('livingComparison');
 let busy=false;
 const active=()=>!!BYTE_NDT.elasticOperator?.active;
 const state=()=>C.elastic_3d_comparison||null;
 const physicalConfig=value=>Object.fromEntries(Object.entries(value||{}).filter(([key])=>key!=='front_revision'));
 const subset=(value,keys)=>Object.fromEntries(keys.map(key=>[key,value[key]]));
 function context(includePose=true){const value={access_surface:C.manual_scan?.active_surface||'MAIN',geometry:C.geometry,material:C.material,probe:C.mwb,configuration:physicalConfig(C.elastic_3d_configuration),gate:currentGate(),gate_name:document.getElementById('gate').value};if(includePose)value.pose={azimuth_deg:az,z_mm:z,heading_deg:heading};return clone(value);}
 function compatibleContext(reference,includePose=true){const saved=clone(reference.context);if(!includePose)delete saved.pose;return same(saved,context(includePose));}
 function log(kind,details={}){
  if(BYTE_NDT.examinationLog)return BYTE_NDT.examinationLog.append(kind,details);
  C.acoustic_journal=C.acoustic_journal||{schema:'BYTE_NDT_ACOUSTIC_JOURNAL_V1',events:[]};
  const events=C.acoustic_journal.events;
  events.push({sequence:events.length+1,utc:new Date().toISOString(),kind,signal_model:C.elastic_3d_configuration?.inner_wall_reflection?(C.elastic_3d_configuration?.wall_reflection_count===3?'FINITE_3D_CRACK_WEDGE_DIRECT_PLUS_THREE_WALL_REFLECTIONS_PER_LEG_V1':'FINITE_3D_CRACK_WEDGE_DIRECT_PLUS_ONE_INNER_REFLECTION_PER_LEG_V1'):'FINITE_3D_CRACK_WEDGE_SINGLE_TRANSMISSION_RADIATIVE_PORT_V1',pose:{azimuth_deg:az,z_mm:z,heading_deg:heading},context:context(),instrument_calibration_applied_to_rf:false,details:clone(details)});
 }
 function selectFlaw(id){const selected=document.getElementById('scatterTarget');if(Array.from(selected.options).some(o=>o.value===id))selected.value=id;document.getElementById('livingFlaw').value=id;livingLoad();}
 async function calculate(){const result=await BYTE_NDT.manualExam.setPose({azimuth_deg:az,z_mm:z,heading_deg:heading});if(!result.accepted)throw Error('POSE_REJECTED');return BYTE_NDT.manualExam.getRF();}
 async function freeze(){
  if(state()?.reference)throw Error(T('Une référence 3D est déjà figée. Démarrer une nouvelle comparaison pour la remplacer.','A 3D reference is already frozen. Start a new comparison to replace it.'));
  const id=document.getElementById('livingFlaw').value,d=C.indications.find(f=>f.id===id);
  if(!d||d.enabled===false||d.diameter_mm!=null)throw Error(T('Choisir une indication plane active.','Select an enabled planar flaw.'));
  log('REFERENCE_REQUESTED',{indication_id:id});selectFlaw(id);const rf=await calculate();
  if(rf.indication.id!==id)throw Error('CALCULATED_FLAW_MISMATCH');
  const reference={id:'ELASTIC_REF_'+Date.now(),rf:clone(rf),scale_pm:Number(document.getElementById('elasticScale').value),indications:clone(C.indications),context:context()};
  C.elastic_3d_comparison={schema:'BYTE_NDT_ELASTIC_COMPARISON_V1',reference,variant:null,history:[]};
  log('REFERENCE_FROZEN',{reference_id:reference.id,indication:rf.indication,model:rf.model,code_revision:rf.runtime.code_revision});
  message.textContent=T('Référence RF 3D figée. Modifier un seul paramètre puis appliquer.','3D RF reference frozen. Change one parameter, then apply.');paint();return clone(reference);
 }
 async function apply(){
  const trial=state(),ref=trial?.reference;if(!ref)throw Error(T('Figer d’abord la référence 3D.','Freeze a 3D reference first.'));
  if(!compatibleContext(ref))throw Error(T('Pose ou réglages modifiés : restaurer la pose et les réglages de référence.','Pose or settings changed: restore the reference pose and settings.'));
  const id=ref.rf.indication.id;if(document.getElementById('livingFlaw').value!==id)throw Error('REFERENCE_FLAW_REQUIRED');
  const baseline=ref.indications.find(d=>d.id===id),next=clone(baseline);
  for(const key of livingFields){const input=document.getElementById('living_'+key);if(input.disabled)continue;if(input.value.trim()===''||!Number.isFinite(Number(input.value)))throw Error(T('Valeur numérique invalide.','Invalid numeric value.'));next[key]=Number(input.value);}
  const changed=livingFields.filter(key=>!same(next[key]??null,baseline[key]??null));
  if(changed.length!==1)throw Error(T('Modifier exactement un paramètre par rapport à la référence.','Change exactly one parameter relative to the reference.'));
  if(next.depth_mm<=0||next.depth_mm>=C.geometry.main_thickness_mm||next.length_mm<=0||next.width_mm<=0)throw Error(T('Dimensions ou profondeur hors limites.','Dimensions or depth outside limits.'));
  log('VARIANT_REQUESTED',{reference_id:ref.id,parameter:changed[0],before:baseline[changed[0]],after:next[changed[0]]});
  const previous=clone(C.indications);C.indications=clone(ref.indications);Object.assign(C.indications.find(d=>d.id===id),next);
  try{
   const rf=await calculate();if(!compatibleContext(ref)||!same(rf.pose,ref.rf.pose))throw Error('REFERENCE_CONTEXT_CHANGED_DURING_CALCULATION');
   const entry={id:ref.id+'_VARIANT_'+(trial.history.length+1),kind:'VARIANT',parameter:changed[0],before:baseline[changed[0]],after:next[changed[0]],rf:clone(rf)};
   trial.variant=entry;trial.history.push(clone(entry));
   log('VARIANT_CALCULATED',{reference_id:ref.id,variant_id:entry.id,parameter:entry.parameter,before:entry.before,after:entry.after,model:rf.model,code_revision:rf.runtime.code_revision});
   message.textContent=T('Variante 3D calculée et conservée : ','3D variant calculated and retained: ')+entry.parameter;paint();return clone(entry);
  }catch(error){C.indications=previous;log('VARIANT_REJECTED',{reference_id:ref.id,error:error.message});throw error;}
 }
 async function restore(){
  const trial=state(),ref=trial?.reference;if(!ref)throw Error(T('Aucune référence 3D figée.','No frozen 3D reference.'));
  if(!compatibleContext(ref,false))throw Error(T('Géométrie, sonde, matériau, porte ou moteur modifiés : reprendre le dossier de référence.','Geometry, probe, material, gate or engine changed: resume the reference dossier.'));
  C.indications=clone(ref.indications);selectFlaw(ref.rf.indication.id);
  const result=await BYTE_NDT.manualExam.setPose(ref.rf.pose);if(!result.accepted)throw Error('REFERENCE_POSE_REJECTED');
  const rf=BYTE_NDT.manualExam.getRF();if(!compatibleContext(ref))throw Error('REFERENCE_CONTEXT_CHANGED_DURING_CALCULATION');
  const entry={id:ref.id+'_RETURN_'+(trial.history.length+1),kind:'RETURN',rf:clone(rf)};trial.variant=entry;trial.history.push(clone(entry));
  log('REFERENCE_RESTORED',{reference_id:ref.id,return_id:entry.id,model:rf.model});
  message.textContent=T('Référence 3D rétablie ; historique conservé.','3D reference restored; history retained.');paint();return clone(entry);
 }
 function reset(){
  if(state())C.elastic_3d_comparison_history=[...(C.elastic_3d_comparison_history||[]),clone(state())];
  delete C.elastic_3d_comparison;log('COMPARISON_STARTED');message.textContent=T('Nouvelle comparaison 3D. Les séries précédentes sont conservées.','New 3D comparison. Previous series are retained.');paint();
 }
 function compatibleRecord(sample){const rf=sample?.elastic_3d_rf;if(!rf)return false;return !(!same(rf.geometry,subset(C.geometry,Object.keys(rf.geometry)))||!same(physicalConfig(rf.configuration),physicalConfig(C.elastic_3d_configuration))||!same(rf.probe,Object.fromEntries(Object.keys(rf.probe).map(k=>[k,C.mwb[k]])))||!same(rf.indication,subset(C.indications.find(d=>d.id===rf.indication.id)||{},Object.keys(rf.indication)))||rf.material?.shear_m_s!==C.material.VT_m_s)&&same(sample.probe,C.mwb)&&same(sample.gate_bounds,currentGate());}
 async function fromPoint(index){
  const sample=samples[index],rf=sample?.elastic_3d_rf;if(!rf)throw Error('SAVED_3D_RF_REQUIRED');
  if(state()?.reference)throw Error(T('Démarrer une nouvelle comparaison avant de changer de référence.','Start a new comparison before changing reference.'));
  if(!compatibleRecord(sample))throw Error(T('Le contexte enregistré diffère du cas courant. Reprendre le dossier correspondant.','Saved context differs from the current case. Resume the matching dossier.'));
  if((rf.access_surface||'MAIN')!==(C.manual_scan?.active_surface||'MAIN'))BYTE_NDT.manualExam.selectAccess(rf.access_surface||'MAIN');const moved=await BYTE_NDT.manualExam.setPose(rf.pose);if(!moved.accepted)throw Error('POSE_REJECTED');selectFlaw(rf.indication.id);await freeze();
  document.getElementById('instructor').checked=true;BYTE_NDT.manualWorkflow.show('flaws');draw();return index;
 }
 function peak(rf){let index=0;rf.envelope_displacement_m.forEach((v,i)=>{if(v>rf.envelope_displacement_m[index])index=i;});return {amplitude:rf.envelope_displacement_m[index],time:rf.time_us[index]};}
 function paint(){
  if(!active())return;
  const canvas=document.getElementById('variationRFComparison'),g=canvas.getContext('2d');g.fillStyle='#071f29';g.fillRect(0,0,720,300);g.font='13px Arial';g.fillStyle='#d5e7ee';
  g.fillText(T('RF 3D · gris : référence · orange : variante · échelle commune','3D RF · grey: reference · orange: variant · common scale'),15,22);
  if(busy){g.fillText(T('Calcul RF 3D en cours…','Computing 3D RF…'),25,65);output.textContent='';return;}
  const trial=state();if(!trial?.reference){g.fillText(T('Figer une référence 3D à la pose choisie.','Freeze a 3D reference at the selected pose.'),25,65);output.textContent='';return;}
  if(!compatibleContext(trial.reference)){g.fillText(T('Comparaison suspendue : pose ou réglages modifiés.','Comparison suspended: pose or settings changed.'),25,65);output.textContent=T('Comparaison suspendue.','Comparison suspended.');return;}
  const curves=[[trial.reference.rf,'#bbc7cf'],...(trial.variant?[[trial.variant.rf,'#ffb347']]:[])];
  const first=Math.min(...curves.map(([r])=>r.time_us[0])),last=Math.max(...curves.map(([r])=>r.time_us.at(-1))),range=Number(document.getElementById('elasticScale').value),signed=document.getElementById('variationRFMode').value==='rf';
  for(const [rf,color] of curves){g.strokeStyle=color;g.beginPath();const values=signed?rf.rf_displacement_m:rf.envelope_displacement_m;values.forEach((v,i)=>{const x=45+650*(rf.time_us[i]-first)/(last-first),y=(signed?150:255)-Math.max(signed?-1:0,Math.min(1,v/(range*1e-12)))*(signed?105:200);i?g.lineTo(x,y):g.moveTo(x,y);});g.stroke();}
  g.fillStyle='#d5e7ee';g.fillText(first.toFixed(2)+' → '+last.toFixed(2)+' µs · '+(signed?'±':'0–')+range+' pm',40,285);
  output.textContent='';if(trial.variant){const a=peak(trial.reference.rf),b=peak(trial.variant.rf);output.textContent=T('Maxima dans les fenêtres RF sauvegardées : ','Peaks in saved RF windows: ')+(a.amplitude*1e12).toPrecision(5)+' → '+(b.amplitude*1e12).toPrecision(5)+' pm · Δ '+(a.amplitude>0&&b.amplitude>0?(20*Math.log10(b.amplitude/a.amplitude)).toFixed(3):'—')+' dB · Δt '+(b.time-a.time).toFixed(4)+' µs';}
 }
 async function run(fn){if(busy)throw Error('COMPARISON_BUSY');busy=true;sync(true);message.textContent=T('Calcul RF 3D en cours…','Computing 3D RF…');try{return await fn();}catch(e){message.textContent=e.message;throw e;}finally{busy=false;sync(active());paint();}}
 function sync(on){const note=document.getElementById('elasticComparisonNote');if(note)note.hidden=true;for(const id of ids)document.getElementById(id).disabled=on?busy:false;for(const id of ['variationRFComparison','livingComparison'])document.getElementById(id).hidden=false;document.getElementById('variationRFMode').parentElement.hidden=false;const p=document.getElementById('variationPoseMessage');if(on&&p.textContent.includes('3D'))p.textContent='';}
 const actions={livingFreeze:freeze,livingApply:apply,livingRestore:restore,livingNewSeries:reset,compareSelectedPose:()=>fromPoint(Number(document.getElementById('reviewPoint').value)),compareRecordedMaximum:()=>{
  let best=-1,value=-1;for(const [i,s] of samples.entries()){const rf=s.elastic_3d_rf;if(!compatibleRecord(s))continue;const p=peak(rf);if(p.amplitude>value){best=i;value=p.amplitude;}}if(best<0)throw Error('NO_COMPATIBLE_3D_POINT');return fromPoint(best);
 }};
 for(const id of ids)document.getElementById(id).onclick=function(){if(!active())return original.get(id)?.apply(this,arguments);run(actions[id]).catch(()=>{});};
 const previousDraw=drawLivingEditor;drawLivingEditor=function(){const saved=livingEdit.reference;if(active())livingEdit.reference=state()?.reference?{indications:state().reference.indications,exam_key:'PHYSICAL_3D_PREVIEW_ONLY'}:null;try{previousDraw();}finally{livingEdit.reference=saved;}if(active())paint();};
 const rangeLabel=document.createElement('label');rangeLabel.textContent=T('Échelle commune ± ','Common scale ± ');const rangeSelect=document.createElement('select');for(const value of [.01,.02,.05,.1,.2,.5,1,2,5,10,20,50,100,200,500,1000]){const option=document.createElement('option');option.value=String(value);option.textContent=String(value);rangeSelect.append(option);}rangeSelect.id='elasticComparisonRange';rangeLabel.append(rangeSelect,document.createTextNode(' pm'));document.getElementById('variationRFComparison').before(rangeLabel);rangeSelect.onchange=()=>{BYTE_NDT.manualExam.setRFDisplayRangePm(Number(rangeSelect.value));paint();};
 const scalarScope=document.querySelector('#livingControls > p.small:last-child'),scalarScopeText=scalarScope?.textContent;
 const oldSync=sync;sync=function(on){oldSync(on);rangeLabel.hidden=!on;rangeSelect.value=String(C.elastic_3d_display?.scale_pm||100);if(scalarScope)scalarScope.textContent=on?T('Comparaison de RF mécaniques 3D à pose et réglages identiques. Matériau isotrope ; aucune cristallographie orientée ni qualification instrument. Le mode Instructeur est pédagogique, sans authentification.','Mechanical 3D RF comparison at identical pose and settings. Isotropic material; no oriented crystallography or instrument qualification. Instructor mode is educational, without authentication.'):scalarScopeText;};
 const mode=document.getElementById('variationRFMode'),previousMode=mode.onchange;mode.onchange=function(){if(active())paint();else previousMode?.apply(this,arguments);};
 BYTE_NDT.physicalComparison={sync,freeze:()=>run(freeze),apply:()=>run(apply),restore:()=>run(restore),reset:()=>run(reset),get busy(){return busy;}};
})();
