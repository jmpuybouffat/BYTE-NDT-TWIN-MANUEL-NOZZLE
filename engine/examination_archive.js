/* Lossless structural deduplication. RF/calibration arrays are never changed. */
(function(root){
 const SCHEMA='BYTE_NDT_EXAMINATION_ARCHIVE_DEDUP_V1',same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 function compactPlan(plan){if(!plan)return plan;const first=plan.configurations?.flatMap(c=>c.routes).find(r=>r.pose_frame)?.pose_frame;if(!first)return plan;return {...plan,shared_route_pose_frame:first,configurations:plan.configurations.map(c=>({...c,routes:c.routes.map(r=>{if(!same(r.pose_frame,first))return r;const value={...r};delete value.pose_frame;return value;})}))};}
 function expandPlan(plan){if(!plan?.shared_route_pose_frame)return plan;const {shared_route_pose_frame:shared,...rest}=plan;return {...rest,configurations:rest.configurations.map(c=>({...c,routes:c.routes.map(r=>r.pose_frame?r:{...r,pose_frame:shared})}))};}
 function pack(value,access){if(value.examination_archive)return value;const surface=access||value.manual_scan?.active_surface||value.manual_scan_band_plan?.access_surface||'MAIN',plans=value.manual_scan_band_plans;
  const alias=!!(value.manual_scan_band_plan&&plans?.[surface]&&same(value.manual_scan_band_plan,plans[surface]));
  const out={...value,examination_archive:{schema:SCHEMA,active_plan_access:surface,active_plan_from_map:alias}};
  if(plans)out.manual_scan_band_plans=Object.fromEntries(Object.entries(plans).map(([k,p])=>[k,compactPlan(p)]));
  if(alias)delete out.manual_scan_band_plan;else if(value.manual_scan_band_plan)out.manual_scan_band_plan=compactPlan(value.manual_scan_band_plan);
  return out;
 }
 function unpack(value){if(value?.examination_archive?.schema!==SCHEMA)return value;const {examination_archive:meta,...out}=value;
  if(value.manual_scan_band_plans)out.manual_scan_band_plans=Object.fromEntries(Object.entries(value.manual_scan_band_plans).map(([k,p])=>[k,expandPlan(p)]));
  if(value.manual_scan_band_plan)out.manual_scan_band_plan=expandPlan(value.manual_scan_band_plan);
  if(meta.active_plan_from_map){if(!out.manual_scan_band_plans?.[meta.active_plan_access])throw Error('ARCHIVE_ACTIVE_PLAN_MISSING');out.manual_scan_band_plan=out.manual_scan_band_plans[meta.active_plan_access];}
  return out;
 }
 function restoreInto(value){if(value?.examination_archive?.schema!==SCHEMA)return value;const restored=unpack(value);for(const key of Object.keys(value))delete value[key];Object.assign(value,restored);return value;}
 const api={pack,unpack,restoreInto};root.ExaminationArchive=api;if(typeof module!=='undefined')module.exports=api;
})(typeof window==='undefined'?globalThis:window);
