"""Expand losslessly deduplicated JSON examinations before the usual checks."""
SCHEMA='BYTE_NDT_EXAMINATION_ARCHIVE_DEDUP_V1'


def compact_plan(plan):
    if not isinstance(plan,dict):return plan
    shared=next((r['pose_frame'] for c in plan.get('configurations',[]) for r in c['routes'] if r.get('pose_frame')),None)
    if shared is None:return plan
    return {**plan,'shared_route_pose_frame':shared,'configurations':[
        {**c,'routes':[{k:v for k,v in r.items() if k!='pose_frame'} if r.get('pose_frame')==shared else r for r in c['routes']]}
        for c in plan['configurations']]}


def pack(value):
    if value.get('examination_archive'):return value
    surface=value.get('manual_scan',{}).get('active_surface') or (value.get('manual_scan_band_plan') or {}).get('access_surface','MAIN')
    plans=value.get('manual_scan_band_plans',{});active=value.get('manual_scan_band_plan')
    alias=bool(active and surface in plans and active==plans[surface])
    out={**value,'examination_archive':dict(schema=SCHEMA,active_plan_access=surface,active_plan_from_map=alias)}
    if 'manual_scan_band_plans' in value:out['manual_scan_band_plans']={k:compact_plan(p) for k,p in plans.items()}
    if alias:out.pop('manual_scan_band_plan',None)
    elif active:out['manual_scan_band_plan']=compact_plan(active)
    return out


def expand_plan(plan):
    if not isinstance(plan,dict) or 'shared_route_pose_frame' not in plan:return plan
    shared=plan['shared_route_pose_frame']
    out={k:v for k,v in plan.items() if k!='shared_route_pose_frame'}
    out['configurations']=[{**c,'routes':[{**r,'pose_frame':r.get('pose_frame',shared)} for r in c['routes']]} for c in plan['configurations']]
    return out


def unpack(value):
    if not isinstance(value,dict) or value.get('examination_archive',{}).get('schema')!=SCHEMA:return value
    meta=value['examination_archive'];out={k:v for k,v in value.items() if k!='examination_archive'}
    if 'manual_scan_band_plans' in out:out['manual_scan_band_plans']={k:expand_plan(p) for k,p in out['manual_scan_band_plans'].items()}
    if out.get('manual_scan_band_plan'):out['manual_scan_band_plan']=expand_plan(out['manual_scan_band_plan'])
    if meta.get('active_plan_from_map'):
        plans=out.get('manual_scan_band_plans',{})
        if meta['active_plan_access'] not in plans:raise ValueError('ARCHIVE_ACTIVE_PLAN_MISSING')
        out['manual_scan_band_plan']=plans[meta['active_plan_access']]
    return out
