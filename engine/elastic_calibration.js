/* Clock-time gain for a matching mechanical RF; raw arrays are never replaced. */
const ElasticCalibration=(()=>{
 const clone=v=>JSON.parse(JSON.stringify(v));
 const stable=v=>JSON.stringify(v,(_,x)=>x&&typeof x==='object'&&!Array.isArray(x)?Object.fromEntries(Object.keys(x).sort().map(k=>[k,x[k]])):x);
 const same=(a,b)=>stable(a)===stable(b);
 const physics=config=>{const out={};for(const k of ['steel_density','steel_longitudinal','wedge_density','wedge_longitudinal','wedge_shear','wedge_source_height'])out[k]=config?.[k];out.source_aperture=config?.source_aperture||'POINT';if(out.source_aperture==='RECTANGULAR')for(const k of ['aperture_width_mm','aperture_height_mm','aperture_order'])out[k]=config[k];return out;};
 function configurationError(profile,probe,material,configuration){
  if(!profile||profile.schema!=='BYTE_NDT_ELASTIC_SDH_CALIBRATION_V1')return 'NO_ELASTIC_PROFILE';
  if(!same(profile.probe,probe))return 'PROBE_MISMATCH';
  if(!same(profile.material,Object.fromEntries(['density_kg_m3','longitudinal_m_s','shear_m_s'].map(k=>[k,material?.[k]]))))return 'MATERIAL_MISMATCH';
  if(!same(physics(profile.source_configuration),physics(configuration)))return 'SOURCE_CONFIGURATION_MISMATCH';
  if(profile.source_engine_revision!==configuration?.engine_revision)return 'ENGINE_REVISION_MISMATCH';return null;
 }
 function compatible(profile,rf){
  if(!profile||profile.schema!=='BYTE_NDT_ELASTIC_SDH_CALIBRATION_V1')return 'NO_ELASTIC_PROFILE';
  if(!rf)return 'RF_NOT_CURRENT';
  const mismatch=configurationError(profile,rf.probe,rf.material,rf.configuration);if(mismatch)return mismatch;
  if(rf.analytic_force_peak_N!==1)return 'FORCE_NORMALIZATION_MISMATCH';
  const allowed=['FINITE_3D_CRACK_WEDGE_SINGLE_TRANSMISSION_RADIATIVE_PORT_V1','FINITE_3D_CRACK_WEDGE_DIRECT_PLUS_ONE_INNER_REFLECTION_PER_LEG_V1','FINITE_3D_CRACK_WEDGE_DIRECT_PLUS_THREE_WALL_REFLECTIONS_PER_LEG_V1'];
  if(!allowed.includes(rf.model)&&!(rf.model==='WEDGE_SDH_ELASTIC_CYLINDER_FACTORIZED_SAME_MODE_PORT_V1'&&rf.response_kind==='ELASTIC_CALIBRATION_REFERENCE'))return 'RF_MODEL_MISMATCH';
  return null;
 }
 function compact(profile){const out=clone(profile);out.references=out.references.map(({rf,...rest})=>rest);return out;}
 function apply(rf,profile,examinationGainDb=0){
  const error=compatible(profile,rf);if(error)return {status:error,profile_id:null};
  if(!profile.active)return {status:'NOT_ENABLED',profile_id:null};
  const refs=profile.references,target=profile.target_displacement_m,transfer=profile.transfer;if(!Number.isFinite(examinationGainDb)||examinationGainDb<0||examinationGainDb>60)return {status:'INVALID_EXAMINATION_GAIN',profile_id:null};
  if(!Array.isArray(refs)||refs.length<2||!Number.isFinite(target)||target<=0||!transfer||!Number.isFinite(transfer.correction_db)||Math.abs(transfer.correction_db)>80||!transfer.method?.trim())return {status:'INVALID_ELASTIC_PROFILE',profile_id:null};
  if(refs.some((r,i)=>!Number.isFinite(r.peak_time_us)||!Number.isFinite(r.peak_displacement_m)||r.peak_displacement_m<=0||(i&&r.peak_time_us<=refs[i-1].peak_time_us)))return {status:'INVALID_ELASTIC_REFERENCE_KNOTS',profile_id:null};
  const n=rf.time_us?.length;
  if(!n||!['rf_displacement_m','envelope_displacement_m'].every(k=>Array.isArray(rf[k])&&rf[k].length===n&&rf[k].every(Number.isFinite))||!rf.time_us.every((t,i)=>Number.isFinite(t)&&(!i||t>rf.time_us[i-1])))return {status:'INVALID_RF',profile_id:null};
  const low=refs[0].peak_time_us,high=refs.at(-1).peak_time_us,gains=refs.map(r=>20*Math.log10(target/r.peak_displacement_m));
  const supported=[],gain=[],corrected=[],envelope=[];
  for(let i=0;i<n;i++){
   const t=rf.time_us[i],ok=t>=low&&t<=high;supported.push(ok);
   if(!ok){gain.push(null);corrected.push(null);envelope.push(null);continue;}
   let j=0;while(j<refs.length-2&&t>refs[j+1].peak_time_us)j++;
   const q=(t-refs[j].peak_time_us)/(refs[j+1].peak_time_us-refs[j].peak_time_us);
   const db=gains[j]+q*(gains[j+1]-gains[j])+transfer.correction_db+examinationGainDb,factor=10**(db/20);
   gain.push(db);corrected.push(rf.rf_displacement_m[i]*factor);envelope.push(rf.envelope_displacement_m[i]*factor);
  }
  return {status:supported.some(Boolean)?'NUMERICAL_ELASTIC_GAIN_APPLIED':'OUTSIDE_ELASTIC_REFERENCE_TIME_RANGE',
   profile_id:supported.some(Boolean)?profile.id:null,profile:compact(profile),
   time_us:rf.time_us.slice(),supported,gain_db:gain,rf_displacement_m:corrected,envelope_displacement_m:envelope,
   units:'m',display_unit:'pm',examination_gain_db:examinationGainDb,scope:'MECHANICAL_EQUIVALENT_AFTER_NUMERICAL_GAIN_NOT_INSTRUMENT_QUALIFICATION',
   extrapolation:'REFUSED',reference_time_range_us:[low,high]};
 }
 function view(sample){const raw=sample?.elastic_3d_rf,correction=sample?.calibration_analysis;
  if(!raw||correction?.status!=='NUMERICAL_ELASTIC_GAIN_APPLIED')return sample;
  return {...sample,elastic_3d_rf:{...raw,rf_displacement_m:correction.rf_displacement_m,envelope_displacement_m:correction.envelope_displacement_m,components_rf:null,corrected_display:true}};
 }
 function readout(correction,gate){if(correction?.status!=='NUMERICAL_ELASTIC_GAIN_APPLIED')return null;let index=-1,value=-1;correction.time_us.forEach((t,i)=>{const a=correction.envelope_displacement_m[i];if(correction.supported[i]&&Number.isFinite(a)&&t>=gate.start&&t<=gate.end&&a>value){index=i;value=a;}});if(index<0)return null;const t=correction.time_us[index],fit=correction.profile.time_readout;return {peak_time_us:t,peak_equivalent_pm:value*1e12,TT_equivalent_distance_mm:fit?(t-fit.zero_us)*fit.equivalent_velocity_m_s/2000:null,scope:'TT_EQUIVALENT_DISTANCE_NOT_UNIQUE_MIXED_MODE_GEOMETRIC_PATH'};}
 function statusText(code,T=(a,b)=>a){const labels={NUMERICAL_ELASTIC_GAIN_APPLIED:['Gain numérique appliqué','Numerical gain applied'],OUTSIDE_ELASTIC_REFERENCE_TIME_RANGE:['Hors plage d’étalonnage — RF brut','Outside calibration range — raw RF'],NO_ELASTIC_PROFILE:['Aucun profil élastique','No elastic profile'],NOT_ENABLED:['Profil non activé','Profile not enabled'],RF_NOT_CURRENT:['RF de la pose courante en attente','Current-pose RF pending'],PROBE_MISMATCH:['Sonde différente du profil','Probe differs from profile'],MATERIAL_MISMATCH:['Matériau différent du profil','Material differs from profile'],SOURCE_CONFIGURATION_MISMATCH:['Source différente du profil','Source differs from profile'],ENGINE_REVISION_MISMATCH:['Références à recalculer pour cette version','Recompute references for this version']};return labels[code]?T(...labels[code]):code;}
 return {apply,compatible,configurationError,physics,compact,view,readout,statusText};
})();
if(typeof module!=='undefined')module.exports=ElasticCalibration;
