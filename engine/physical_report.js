/* Readable export of immutable 3D captures; never recomputes acoustic fields. */
(function(){
 const originalSummary=standardReport;
 standardReport=function(){
  const report=originalSummary(),models=[...new Set(samples.map(s=>s.signal_model).filter(Boolean))];
  if(samples.some(s=>s.elastic_3d_rf)||C.elastic_3d_configuration?.active){
   report.model=models.length===1?models[0]:(models.length?'MIXED_RECORDED_SIGNAL_MODELS':(C.elastic_3d_configuration?.inner_wall_reflection?(C.elastic_3d_configuration?.wall_reflection_count===3?'FINITE_3D_CRACK_WEDGE_DIRECT_PLUS_THREE_WALL_REFLECTIONS_PER_LEG_V1':'FINITE_3D_CRACK_WEDGE_DIRECT_PLUS_ONE_INNER_REFLECTION_PER_LEG_V1'):'FINITE_3D_CRACK_WEDGE_SINGLE_TRANSMISSION_RADIATIVE_PORT_V1'));
   report.access_records=Object.fromEntries(['MAIN','BRANCH'].map(access=>[access,samples.map((s,i)=>({s,i})).filter(x=>(x.s.access_surface||x.s.elastic_3d_rf?.access_surface||'MAIN')===access).map(x=>({point:x.i+1,indication_id:x.s.elastic_3d_rf?.indication?.id}))]));report.numerical_elastic_correction_profiles=[...new Set(samples.map(s=>s.calibration_id).filter(Boolean))];report.recorded_signal_models=models;report.instrument_calibration_applied_to_3d_rf=false;
  }
  return report;
 };
 const escape=v=>String(v??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const section=(title,value)=>'<h2>'+escape(title)+'</h2><pre>'+escape(JSON.stringify(value,null,2))+'</pre>';
 function physicalReport(){
  let html='<!doctype html><meta charset="utf-8"><title>BYTE NDT · RF 3D</title><style>body{font:15px system-ui;margin:30px;max-width:1100px}pre{white-space:pre-wrap;overflow-wrap:anywhere}img{width:100%;max-width:900px}article{break-inside:avoid}h2{margin-top:30px}</style>';
  html+='<h1>'+escape(T('Compte rendu du twin manuel · RF 3D sauvegardés','Manual twin report · saved 3D RF'))+'</h1><p>'+escape(T('Calcul mécanique de recherche, sans étalonnage instrument ni validation de couverture ou d’acceptation. Les images proviennent des RF enregistrés ; aucun nouveau calcul acoustique. Conserver le JSON complet pour reprendre les données.','Research mechanical calculation, without instrument calibration, coverage or acceptance validation. Images use recorded RF; no new acoustic calculation. Keep the complete JSON to restore the data.'))+'</p>';
  html+=section(T('Opérateur, procédure et observations','Operator, procedure and observations'),standardReport());
  if(C.manual_scan_band_plan){const p=C.manual_scan_band_plan;html+=section(T('Préparation des bandes — couverture complète non démontrée','Scan-band preparation — complete coverage not demonstrated'),{schema:p.schema,status:p.status,current_case_status:BYTE_NDT.scanBandPreparation?.status(),source_fingerprint:p.source_fingerprint,planner_revision:p.planner_revision,sampled_targets:p.sampled_targets,targets_with_geometric_ray:p.targets_with_geometric_ray,sampled_targets_with_accessible_ray:p.sampled_targets_with_accessible_ray,sampled_targets_without_ray:p.sampled_targets_without_ray,sampled_targets_without_accessible_ray:p.sampled_targets_without_accessible_ray,complete_volume_coverage_proven:p.complete_volume_coverage_proven,footprint_dimensions_assumed:p.footprint_dimensions_assumed,target_audit:p.target_audit,configurations:p.configurations.map(c=>({angle_deg:c.angle_deg,reflections:c.reflections,legs:c.legs,side:c.side,routes:c.routes.length,access_passed:c.routes.filter(r=>r.access_status==='NINE_POINT_FOOTPRINT_CHECK_PASSED').length}))});for(const id of ['scanBandModel','scanBandCut','scanBandCanvas']){const cv=document.getElementById(id);if(cv)html+='<img src="'+cv.toDataURL('image/png')+'">';}}
  const selectedFamily=document.getElementById('archivedRFFamily')?.value||'TOTAL';
  const selectedRange=Number(document.getElementById('archivedRFPhysicalRange')?.value||100);
  for(const [index,sample] of samples.entries()){
   html+='<article><h2>'+escape(T('Point enregistré ','Recorded point ')+(index+1))+'</h2>';
   html+=section(T('Position et réglages enregistrés','Recorded pose and settings'),{access_surface:sample.access_surface||sample.elastic_3d_rf?.access_surface||'MAIN',probe_pose_world:sample.probe_pose_world||sample.elastic_3d_rf?.probe_pose_world,azimuth_deg:sample.azimuth_deg,z_mm:sample.z_mm,heading_deg:sample.heading_deg,probe:sample.probe,signal_model:sample.signal_model,gate:sample.gate_bounds,scan_guidance:sample.scan_guidance,requested_calibration_id:sample.attempted_calibration_id,applied_calibration_id:sample.calibration_id,calibration_status:sample.calibration_analysis?.status||sample.status});
   const rf=sample.elastic_3d_rf;
   if(rf){
    html+=section(T('Contexte acoustique enregistré','Recorded acoustic context'),{model:rf.model,scope:rf.scope,access_surface:rf.access_surface||'MAIN',ray_background:rf.ray_background,indication:rf.indication,geometry:rf.geometry,material:rf.material||{status:'NOT_STORED_PER_POINT_IN_THIS_OLDER_RECORD'},configuration:rf.configuration,source:rf.source,source_positions_mm:rf.source_positions_mm,analytic_force_peak_N:rf.analytic_force_peak_N,frequency_min_hz:rf.frequency_hz[0],frequency_max_hz:rf.frequency_hz.at(-1),frequency_count:rf.frequency_hz.length,time_window_us:[rf.time_us[0],rf.time_us.at(-1)],calibration_applied:rf.calibration_applied,runtime:rf.runtime,evaluation_seconds:rf.evaluation_seconds,reused_calculation:rf.reused_calculation||false,original_calculation_seconds:rf.original_calculation_seconds??null});
    if(sample.calibration_analysis?.status==='NUMERICAL_ELASTIC_GAIN_APPLIED'){html+=section(T('Gain numérique enregistré','Saved numerical gain'),{profile_id:sample.calibration_id,profile:sample.calibration_analysis.profile,reference_time_range_us:sample.calibration_analysis.reference_time_range_us});const corrected=document.createElement('canvas');corrected.width=900;corrected.height=330;ArchivedRF.draw(corrected,sample,{mode:'rf',windowMode:'echo',physicalRange:rf.display_scale_pm||100,correction:'CORRECTED'},T);html+='<p>'+escape(T('RF avec gain numérique enregistré · pm équivalents','RF with saved numerical gain · equivalent pm'))+'</p><img src="'+corrected.toDataURL('image/png')+'">';}
    const views=[['TOTAL',rf.display_scale_pm||100]];
    if(selectedFamily!=='TOTAL'&&rf.components_rf?.[selectedFamily])views.push([selectedFamily,selectedRange]);
    for(const [family,range] of views){
     const canvas=document.createElement('canvas');canvas.width=900;canvas.height=330;
     ArchivedRF.draw(canvas,sample,{mode:'rf',windowMode:'echo',pathFamily:family,physicalRange:range},T);
     html+='<p>'+escape(T('RF signé · famille ','Signed RF · family ')+family+' · ±'+range+' pm')+'</p><img alt="'+escape(family)+'" src="'+canvas.toDataURL('image/png')+'">';
    }
   }else html+=section(T('Réponses archivées du modèle précédent','Archived responses from the previous model'),{events:sample.echo_events,correction:sample.calibration_analysis});
   html+='</article>';
  }
  if(BYTE_NDT.examinationLog)html+=section(T('Profil appliqué au modèle courant','Profile applied to current model'),BYTE_NDT.examinationLog.appliedState());
  if(C.elastic_3d_comparison)html+=section(T('Comparaisons RF 3D conservées','Saved 3D RF comparisons'),{reference_id:C.elastic_3d_comparison.reference?.id,reference_context:C.elastic_3d_comparison.reference?.context,history:C.elastic_3d_comparison.history.map(entry=>({id:entry.id,kind:entry.kind,parameter:entry.parameter,before:entry.before,after:entry.after,model:entry.rf.model,pose:entry.rf.pose}))});
  if(C.acoustic_journal)html+=section(T('Journal des opérations','Operation journal'),{schema:C.acoustic_journal.schema,events:C.acoustic_journal.events});
  journalDownload(html,'BYTE_NDT_RAPPORT_MANUEL_'+C.language+'.html','text/html');
 }
 for(const id of ['reportExport','exportDetailedManualReport']){
  const button=document.getElementById(id);if(!button)continue;const original=button.onclick;
  button.onclick=function(){if(samples.some(s=>s.elastic_3d_rf)||C.elastic_3d_configuration?.active)return physicalReport();return original?.apply(this,arguments);};
 }
})();
