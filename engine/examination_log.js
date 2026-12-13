/* Append-only application journal. Source models and profile versions stay explicit. */
(function(){
 const clone=value=>JSON.parse(JSON.stringify(value)),canonical=NozzleJournal.canonical;
 function journal(){C.acoustic_journal=C.acoustic_journal||{schema:'BYTE_NDT_ACOUSTIC_JOURNAL_V1',events:[],profiles:{}};C.acoustic_journal.profiles=C.acoustic_journal.profiles||{};return C.acoustic_journal;}
 function profileReference(profile){
  if(!profile)return null;const store=journal().profiles;
  const content=canonical(profile),found=Object.entries(store).find(([,p])=>canonical(p)===content);
  if(found)return found[0];const id=(profile.id||'DECLARED_PROFILE')+'@'+(Object.keys(store).length+1);store[id]=clone(profile);return id;
 }
 function scanModel(){if(C.elastic_3d_configuration?.active&&!BYTE_NDT.elasticOperator)return 'ARCHIVED_3D_NO_LIVE_ENGINE';return BYTE_NDT.elasticOperator?.active?(C.elastic_3d_configuration?.inner_wall_reflection?'FINITE_3D_CRACK_WEDGE_DIRECT_PLUS_ONE_INNER_REFLECTION_PER_LEG_V1':'FINITE_3D_CRACK_WEDGE_SINGLE_TRANSMISSION_RADIATIVE_PORT_V1'):(scatteringActive()?scatteringState().model:'UNCALIBRATED_HEURISTIC');}
 function append(kind,details={},sourceModel=null){
  const j=journal(),event={sequence:j.events.length+1,utc:new Date().toISOString(),kind,signal_model:sourceModel||scanModel(),scan_signal_model:scanModel(),
   pose:{azimuth_deg:az,z_mm:z,heading_deg:heading},probe:clone(C.mwb),material:clone(C.material),geometry:clone(C.geometry),
   gate:{name:document.getElementById('gate').value,...clone(currentGate())},gain_db:Number(document.getElementById('gain').value),
   profile_reference:profileReference(C.elastic_calibration_session||C.calibration_session),instrument_calibration_applied_to_3d_rf:false,details:clone(details)};
  j.events.push(event);return clone(event);
 }
 function calibrationState(){return {
  profile_reference:profileReference(C.calibration_session),origin:C.calibration_session?.origin||null,
  reference_models:[...new Set([C.calibration_session?.broadband_reference?.model,...(C.calibration_session?.virtual_sdh_source?.readings||[]).map(r=>r.model),...(C.virtual_calibration_readings||[]).map(r=>r.model)].filter(Boolean))],
  v1:{stage:v1Bench.stage,model:clone(v1Bench.model),instrument:clone(v1Bench.instrument),captures:clone(v1Bench.captures),index_measurement_mm:v1Bench.indexMeasurement,settings:clone(v1Bench.studentSettings),verification:clone(v1Bench.verification)},
  sdh_readings:clone(C.virtual_calibration_readings||[]),
  entered_procedure:document.getElementById('calProcedure')?.value||'',entered_edition:document.getElementById('calEdition')?.value||'',
  status_messages:['v1BenchMessage','blockMessage','capturedCurveStatus','transferStatus','calMessage','manualCalibrationLinkStatus'].map(id=>document.getElementById(id)?.textContent||'').filter(Boolean)};}
 function observed(action,before,error=null){const after=calibrationState();append('CALIBRATION_ACTION',{action,before,after,outcome:error?'REJECTED':'OBSERVED_NOT_AUTOMATICALLY_VALIDATED',error:error?.message||null,applied_to_3d_rf:false},(after.reference_models.length>1?'CALIBRATION_WORKBENCH_MULTIPLE_SOURCE_MODELS':after.reference_models[0])||Object.values(after.v1.captures)[0]?.model||'DECLARED_SCALAR_CALIBRATION_WORKBENCH');}
 const calibrationIds=['v1BenchCapture','v1AdoptDistance','v1BenchComplete','v1BenchAttach','v1DefineModel','blockCapture','captureBroadbandSDH','buildCapturedSDHCurve','saveMaterialTransfer','activateManualCalibration','calSave','calExample'];
 document.addEventListener('click',event=>{const id=event.target.closest('button')?.id;if(!calibrationIds.includes(id))return;const before=calibrationState();queueMicrotask(()=>{observed(id,before);updateStatus();});},true);
 for(const [object,key] of [[BYTE_NDT.manualExam,'runCalibrationAction'],[BYTE_NDT.manualExam,'setTransfer'],[BYTE_NDT.v1Calibration,'record'],[BYTE_NDT.v1Calibration,'complete'],[BYTE_NDT.blockCalibration,'record']]){
  if(!object?.[key])continue;const original=object[key];object[key]=function(){const before=calibrationState();try{const result=original.apply(this,arguments);if(result?.then)return result.then(value=>{observed(key,before);return value;},error=>{observed(key,before,error);throw error;});observed(key,before);return result;}catch(error){observed(key,before,error);throw error;}};
 }
 document.addEventListener('change',event=>{const el=event.target;if(!el.id||!el.matches('input,select,textarea')||!/^(v1|block|cal|transfer|materialTransfer)/.test(el.id)||el.type==='file')return;queueMicrotask(()=>append('CALIBRATION_SETTING_CHANGED',{field:el.id,value:el.type==='checkbox'?el.checked:el.value,state:calibrationState()},'OPERATOR_SETTING'));},true);
 document.getElementById('record').addEventListener('click',()=>{const before=samples.length;queueMicrotask(()=>{if(samples.length>before){const sample=samples.at(-1);append('RF_POINT_RECORDED',{point_index:samples.length-1,calibration_id:sample.calibration_id,model:sample.signal_model,code_revision:sample.elastic_3d_rf?.runtime?.code_revision||null},sample.signal_model);}});},true);
 const host=document.createElement('details');host.id='acousticExaminationJournal';const summary=document.createElement('summary');summary.textContent=T('Journal acoustique et profils appliqués','Acoustic journal and applied profiles');host.append(summary);
 const text=document.createElement('p');text.textContent=T('Événements datés, sonde, réglages, origine des références et versions des profils. Le journal conserve les faits et les statuts déclarés ; il ne valide pas automatiquement une norme.','Timed events, probe, settings, reference provenance and profile versions. The journal preserves facts and declared statuses; it does not automatically validate a standard.');host.append(text);
 const exportButton=document.createElement('button');exportButton.id='exportAcousticJournal';exportButton.textContent=T('Télécharger le journal JSON','Download journal JSON');exportButton.onclick=()=>journalDownload(JSON.stringify(clone(journal()),null,2),'BYTE_NDT_JOURNAL_'+C.language+'.json','application/json');host.append(exportButton);
 const view=document.createElement('pre');view.style.cssText='max-height:350px;overflow:auto;white-space:pre-wrap';host.append(view);host.ontoggle=()=>{if(host.open)view.textContent=JSON.stringify(journal().events.map(e=>({sequence:e.sequence,utc:e.utc,kind:e.kind,signal_model:e.signal_model,profile_reference:e.profile_reference})),null,2);};
 const badge=document.createElement('p');badge.id='appliedCalibrationStatus';badge.className='small';badge.style.cssText='padding:8px;background:#eef5fa';document.getElementById('workflowSummary').after(badge);
 function appliedState(){if(C.elastic_calibration_session){let rf=null;try{rf=BYTE_NDT.manualExam.getRF?.();}catch(e){}const p=C.elastic_calibration_session,c=ElasticCalibration.apply(rf,p,Number(document.getElementById('gain').value));return {registered_profile_id:p.id,registered_origin:p.origin,applied_profile_id:c.profile_id,status:c.status,scan_signal_model:scanModel(),instrument_qualification:false};}const profile=C.calibration_session,physical=BYTE_NDT.elasticOperator?.active||(C.elastic_3d_configuration?.active&&!BYTE_NDT.elasticOperator);let status='NO_CALIBRATION';if(profile)status=physical?'PROFILE_NOT_APPLIED_TO_ELASTIC_3D_RF':currentScanCorrection().status;return {registered_profile_id:profile?.id||null,registered_origin:profile?.origin||null,applied_profile_id:!physical&&['POSTPROCESSED','CORRECTED_NUMERICALLY','NO_RECORDED_EVENTS'].includes(status)?profile?.id:null,status,scan_signal_model:scanModel()};}
 function updateStatus(){const value=appliedState();badge.textContent=T('Profil enregistré : ','Saved profile: ')+(value.registered_profile_id||T('aucun','none'))+' · '+T('Origine : ','Origin: ')+(value.registered_origin||'—')+' · '+T('Appliqué au RF courant : ','Applied to current RF: ')+(value.applied_profile_id||T('aucun','none'))+' · '+value.status;}
 window.addEventListener('message',e=>{if(e.source===window.parent&&e.data?.type==='BYTE_NDT_ELASTIC_SERVER')queueMicrotask(updateStatus);});
 window.addEventListener('load',()=>{updateStatus();if(typeof captureBroadbandSDH==='function'){const original=captureBroadbandSDH;captureBroadbandSDH=async function(){const before=calibrationState();try{const result=await original.apply(this,arguments);observed('captureBroadbandSDH',before);return result;}catch(error){observed('captureBroadbandSDH',before,error);throw error;}};BYTE_NDT.manualExam.captureBroadbandSDH=captureBroadbandSDH;}});
 document.getElementById('step_report').append(host);
 BYTE_NDT.examinationLog={append,appliedState,refresh:updateStatus,snapshot:()=>clone(journal()),export:()=>exportButton.click()};
})();
