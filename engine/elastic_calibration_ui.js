/* Connect existing calibration workflow to computed elastic SDH references. */
(function(){
 const copy=v=>JSON.parse(JSON.stringify(v));let configuration=null,flight=null,busy=false;
 const panel=document.createElement('section');panel.id='elasticCalibrationPanel';panel.className='card';panel.hidden=true;
 panel.innerHTML='<h3>'+T('Étalonnage numérique du RF élastique','Numerical elastic RF calibration')+'</h3><p class="small">'+T('Références SDH TT directes calculées avec le même propagateur sous sabot. Gain équivalent mécanique ; aucune qualification instrument. Les hypothèses du modèle cylindrique factorisé restent explicites.','Direct TT SDH references computed with the same wedge propagator. Mechanical-equivalent gain; no instrument qualification. Factorized cylindrical-model assumptions remain explicit.')+'</p><button id="elasticComputeReferences">'+T('Calculer les références SDH élastiques','Compute elastic SDH references')+'</button> <label>'+T('Cible mécanique (pm) ','Mechanical target (pm) ')+'<input id="elasticCalibrationTarget" type="number" min="0.01" max="10000" step="1" value="100"></label> <button id="elasticApplyCalibration">'+T('Appliquer le profil élastique','Apply elastic profile')+'</button> <button id="elasticDisableCalibration">'+T('Revenir au RF brut','Return to raw RF')+'</button><p id="elasticCalibrationStatus" role="status"></p><pre id="elasticCalibrationReferences" style="white-space:pre-wrap"></pre>';
 document.getElementById('step_dac').prepend(panel);
 const modeEntry=document.createElement('section');modeEntry.id='elasticCalibrationEntry';modeEntry.className='card';modeEntry.style.cssText='border:2px solid #087c78;background:#e6f4f3;padding:16px;scroll-margin-top:150px';
 modeEntry.innerHTML='<h3>'+T('CAD / TCG — choisir le calcul acoustique','DAC / TCG — choose acoustic calculation')+'</h3><p>'+T('Le bloc affiché ci-dessous appartient à l’atelier scalaire. Pour poursuivre avec les références SDH élastiques sous sabot, activer ce mode ici.','The block below belongs to the scalar workbench. Enable this mode here to continue with elastic wedge-coupled SDH references.')+'</p><button id="elasticEnableCalibration" style="background:#087c78;color:white;font-weight:bold">'+T('ACTIVER LES RÉFÉRENCES SDH ÉLASTIQUES','ENABLE ELASTIC SDH REFERENCES')+'</button><p id="elasticEnableCalibrationStatus" role="status"></p>';
 document.getElementById('step_dac').prepend(modeEntry);
 modeEntry.querySelector('button').onclick=()=>{modeEntry.querySelector('p[role=status]').textContent=T('Activation des références élastiques…','Enabling elastic references…');BYTE_NDT.elasticV1.enable();modeEntry.querySelector('button').disabled=true;};

 panel.style.scrollMarginTop='150px';
 const scalarBlock=document.getElementById('sdhBlockWorkbench'),scalarCalibration=document.getElementById('calibrationPanel');
 const blockEditor=document.getElementById('blockDim_length_mm')?.closest('details'),editorHome=document.createComment('sdh-block-editor-home');
 if(blockEditor)blockEditor.before(editorHome);
 const blockSummary=document.createElement('p');blockSummary.id='elasticBlockSummary';panel.querySelector('p.small').after(blockSummary);
 const scalarRequests=blockRequest;
 // A model edit in elastic mode must not start a hidden scalar calculation.
 blockRequest=function(){if(BYTE_NDT.elasticOperator?.active){render();return;}return scalarRequests.apply(this,arguments);};
 const scalarNavigation=new Map(['openSDHProbing','navSDHProbing','v1GoSDH'].map(id=>[id,document.getElementById(id)?.onclick]));
 for(const [id,previous] of scalarNavigation){const b=document.getElementById(id);if(b)b.onclick=()=>{if(BYTE_NDT.elasticOperator?.active){BYTE_NDT.manualWorkflow.show('dac');panel.scrollIntoView({block:'start'});}else if(previous)previous();};}
 const stepButton=document.getElementById('stepButton_dac'),previousStep=stepButton.onclick;
 stepButton.onclick=()=>{previousStep();(BYTE_NDT.elasticOperator?.active?panel:modeEntry).scrollIntoView({block:'start'});};

 const oldButtons=new Map(['activateManualCalibration','calSave','calExample','captureBroadbandSDH','blockCapture','buildCapturedSDHCurve'].map(id=>[id,document.getElementById(id)?.disabled]));
 const message=panel.querySelector('#elasticCalibrationStatus'),summary=panel.querySelector('#elasticCalibrationReferences');
 const log=(kind,details)=>BYTE_NDT.examinationLog?.append(kind,details,'WEDGE_SDH_ELASTIC_CYLINDER_FACTORIZED_SAME_MODE_PORT_V1');
 function render(){const on=!!BYTE_NDT.elasticOperator?.active;
  if(on){
   if(blockEditor&&blockEditor.parentElement!==panel)blockSummary.after(blockEditor);
   clearTimeout(blockWorkbench.timer);if(blockWorkbench.worker)blockWorkbench.worker.terminate();blockWorkbench.worker=null;blockWorkbench.pending=false;blockWorkbench.key++;
  }else if(blockEditor&&blockEditor.parentElement===panel)editorHome.after(blockEditor);
  modeEntry.hidden=on;modeEntry.querySelector('button').disabled=!configuration||!!BYTE_NDT.elasticV1?.activating;scalarBlock.hidden=on;scalarCalibration.hidden=on;panel.hidden=!on;
  blockSummary.textContent=T('Bloc déclaré : ','Declared block: ')+blockWorkbench.length_mm+' × '+blockWorkbench.width_mm+' × '+blockWorkbench.thickness_mm+' mm · '+blockWorkbench.holes.map(h=>h.id+' : Ø'+h.diameter_mm+' mm, '+T('profondeur ','depth ')+h.depth_mm+' mm').join(' ; ');
for(const [id,disabled] of oldButtons){const b=document.getElementById(id);if(b)b.disabled=on||disabled;}panel.querySelector('#elasticComputeReferences').disabled=busy;if(blockEditor)for(const e of blockEditor.querySelectorAll('input,button'))e.disabled=on&&busy;
  const p=C.elastic_calibration_session;panel.querySelector('#elasticApplyCalibration').disabled=busy||!p;panel.querySelector('#elasticDisableCalibration').disabled=!p?.active;
  if(p){summary.textContent=p.references.map(r=>r.id+' · '+r.path_mm.toFixed(3)+' mm · '+r.peak_time_us.toFixed(4)+' µs · '+(r.peak_displacement_m*1e12).toPrecision(5)+' pm').join('\n')+'\n'+T('Distance T équivalente : zéro ','T-equivalent distance: zero ')+p.time_readout.zero_us.toFixed(4)+' µs · '+p.time_readout.equivalent_velocity_m_s.toFixed(1)+' m/s\n'+T('Hypothèses : champ uniforme sur la section ; extrémités et obliquité locale non corrigées.','Assumptions: section-uniform beam; end effects and local axial obliquity not corrected.');}
 }
 function compute(){if(BYTE_NDT.elasticOperator?.pending)throw Error('WAIT_FOR_CURRENT_RF_BEFORE_CALIBRATION');if(busy)throw Error('CALIBRATION_BUSY');if(!configuration?.active)throw Error('PHYSICAL_3D_MODE_REQUIRED');
  const probeKeys=['frequency_MHz','refracted_angle_deg','id','name','probe_id'];const mwb=Object.fromEntries(probeKeys.filter(k=>C.mwb[k]!==undefined).map(k=>[k,C.mwb[k]]));
  const input={purpose:'elastic_sdh_calibration',mwb,material:{VT_m_s:C.material.VT_m_s,name:C.material.name},block:{...blockInput(),angle_deg:C.mwb.refracted_angle_deg,reflections_before_target:0}};
  const fingerprint=JSON.stringify({input,configuration}),request_id='SDH_CAL_'+Date.now();flight={input:copy(input),fingerprint,request_id};busy=true;
  message.textContent=T('Calcul des références SDH en cours…','Computing SDH references…');render();log('ELASTIC_CALIBRATION_REQUESTED',{request_id,input});
  window.parent.postMessage({type:'BYTE_NDT_ELASTIC_REQUEST',request:{request_id,fingerprint,input}},'*');return request_id;
 }
 function activate(){const profile=C.elastic_calibration_session;if(!profile)throw Error('ELASTIC_REFERENCES_REQUIRED');
  const target=Number(document.getElementById('elasticCalibrationTarget').value)*1e-12;if(!Number.isFinite(target)||target<=0)throw Error('POSITIVE_TARGET_REQUIRED');
  const keys=['frequency_MHz','refracted_angle_deg','id','name','probe_id'],probe=Object.fromEntries(keys.filter(k=>C.mwb[k]!==undefined).map(k=>[k,C.mwb[k]]));
  const material={density_kg_m3:configuration.steel_density,longitudinal_m_s:configuration.steel_longitudinal,shear_m_s:C.material.VT_m_s};
  const error=ElasticCalibration.configurationError(profile,probe,material,configuration);if(error)throw Error(error);
  const db=Number(document.getElementById('materialTransferDB').value);if(!Number.isFinite(db)||Math.abs(db)>80)throw Error('INVALID_TRANSFER');
  const method=document.getElementById('transferMethod').value.trim()||'NUMERICAL_SAME_MATERIAL_IDEAL_CONTACT_EXERCISE_ASSUMPTION';
  const previous=copy(profile);(C.elastic_calibration_history=C.elastic_calibration_history||[]).push(previous);
  profile.parent_id=profile.id;profile.id=profile.id+'_APPLIED_'+Date.now();profile.active=true;document.getElementById('gain').value='0';profile.target_displacement_m=target;
  profile.transfer={correction_db:db,method,measured:false};profile.procedure=document.getElementById('calProcedure')?.value||'';profile.enabled_utc=new Date().toISOString();
  message.textContent=T('Profil activé pour le scan. Brut conservé ; gain limité à la plage des références. Transfert déclaré : ','Profile enabled for scanning. Raw retained; gain limited to reference range. Declared transfer: ')+db+' dB · '+method;
  log('ELASTIC_CALIBRATION_ENABLED',{profile:ElasticCalibration.compact(profile)});render();BYTE_NDT.elasticOperator.refresh();BYTE_NDT.examinationLog?.refresh();
 }
 function disable(){document.getElementById('gain').value='0';if(C.elastic_calibration_session){C.elastic_calibration_session.active=false;log('ELASTIC_CALIBRATION_DISABLED',{id:C.elastic_calibration_session.id});}message.textContent=T('RF brut : correction désactivée.','Raw RF: correction disabled.');render();BYTE_NDT.elasticOperator.refresh();BYTE_NDT.examinationLog?.refresh();}
 for(const [id,fn] of [['elasticComputeReferences',compute],['elasticApplyCalibration',activate],['elasticDisableCalibration',disable]])document.getElementById(id).onclick=()=>{try{fn();}catch(e){message.textContent=e.message;log('ELASTIC_CALIBRATION_REJECTED',{error:e.message});}};
 window.addEventListener('message',e=>{if(e.source!==window.parent||e.data?.type!=='BYTE_NDT_ELASTIC_SERVER')return;configuration=e.data.configuration;
  const response=e.data.response;if(flight&&response?.request_id===flight.request_id){busy=false;
   if(response.error)message.textContent=response.error;
   else if(response.fingerprint!==flight.fingerprint)message.textContent='CALIBRATION_FINGERPRINT_MISMATCH';
   else{if(C.elastic_calibration_session)(C.elastic_calibration_history=C.elastic_calibration_history||[]).push(copy(C.elastic_calibration_session));C.elastic_calibration_session=copy(response.rf);C.elastic_calibration_session.generated_utc=new Date().toISOString();message.textContent=T('Références calculées, profil non encore appliqué.','References calculated; profile not yet applied.');log('ELASTIC_REFERENCES_COMPUTED',{id:response.rf.id,refinements:response.rf.references.map(r=>r.relative_spectrum_refinement)});}flight=null;BYTE_NDT.elasticOperator.refresh();
  }render();});
 BYTE_NDT.elasticCalibration={compute,activate,disable,apply:rf=>ElasticCalibration.apply(rf,C.elastic_calibration_session,Number(document.getElementById('gain').value)),get busy(){return busy;},refresh:render};
 if(C.elastic_calibration_session?.target_displacement_m)document.getElementById('elasticCalibrationTarget').value=String(C.elastic_calibration_session.target_displacement_m*1e12);
 render();
})();
