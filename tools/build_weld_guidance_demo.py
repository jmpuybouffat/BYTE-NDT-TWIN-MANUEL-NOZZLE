"""Fresh synthetic weld-guidance case. Original local RF demonstration untouched."""
import json,math,hashlib,copy,subprocess
from pathlib import Path
import numpy as np
import elastic_operator
from scan_band_geometry import build
from coverage_geometry import audit
from acoustics.operator_calibration import build as build_calibration
ROOT=Path(__file__).resolve().parents[1]
def main():
 c=json.loads((ROOT/'assets/BYTE_NDT_MANUAL_CALIBRATED_DEMO.json').read_text());c['scan_plan'].update(azimuth_start_deg=-90,azimuth_end_deg=90,z_start_mm=-200,z_end_mm=300)
 c['scan_plan']['points']=[]
 p=build(c);cfg=p['configurations'][0];route=next(r for r in cfg['routes'] if r['access_status']=='NINE_POINT_FOOTPRINT_CHECK_PASSED');target_id=route['target_id'];target=np.array(p['samples'][target_id]['target_mm']);a=math.atan2(target[1],target[0]);radial=np.array([math.cos(a),math.sin(a),0]);circ=np.array([-radial[1],radial[0],0]);direction=target-np.array(route['points_mm'][-2]);normal=-direction/np.linalg.norm(direction)
 f=copy.deepcopy(c['indications'][0]);f.update(id='MF_W1',azimuth_deg=math.degrees(a),z_mm=float(target[2]),depth_mm=float(200-np.linalg.norm(target[:2])),orientation_deg=math.degrees(math.atan2(-normal@circ,-normal[2])),normal_tilt_deg=math.degrees(math.acos(normal@radial)),roll_deg=0,location='Cas synthétique : centre dans le volume racine/couronne du modèle')
 c['indications']=[f];c['manual_resume']=True;c['manual_scan']={'samples':[],'trace':[],'gain_db':0,'current_pose':{k:route[k] for k in ['azimuth_deg','z_mm','heading_deg']}}
 c.pop('manual_scan_band_plan',None);c.pop('manual_scan_guidance',None);c.pop('elastic_3d_comparison',None);c['acoustic_journal']={'schema':'BYTE_NDT_ACOUSTIC_JOURNAL_V1','events':[]};c['elastic_calibration_history']=[]
 conf=c['elastic_3d_configuration'];conf['engine_revision']=elastic_operator.SOURCE_REVISION_AT_IMPORT
 block=c['manual_calibration_block'];block['holes'].append(dict(id='H4',x_mm=110,depth_mm=60,diameter_mm=3,length_mm=10));block['block_label']='SYNTHETIC_120x40x65_4SDH_EXTENDED_CLOCK_RANGE';block['thickness_mm']=65
 profile=build_calibration({'mwb':{k:c['mwb'][k] for k in ['frequency_MHz','refracted_angle_deg','id','name','probe_id'] if k in c['mwb']},'material':c['material'],'block':block},conf,elastic_operator.SOURCE_REVISION_AT_IMPORT)
 profile.update(active=True,target_displacement_m=100e-12,transfer={'correction_db':0,'method':'NUMERICAL_SAME_MATERIAL_IDEAL_CONTACT_EXERCISE_ASSUMPTION','measured':False});c['elastic_calibration_session']=profile
 pose=c['manual_scan']['current_pose'];inp={'pose':pose,'geometry':c['geometry'],'flaw':f,'mwb':profile['probe'],'material':c['material'],'scan_plan':c['scan_plan']};request={'request_id':'GUIDANCE_DEMO_RF','input':inp,'fingerprint':json.dumps({'input':inp,'configuration':conf})};rf=elastic_operator.calculate(request,conf)['rf']
 correction=json.loads(subprocess.check_output(['node','-e',"const K=require('./engine/elastic_calibration.js');const fs=require('fs');const d=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(K.apply(d.rf,d.profile,0)));"],cwd=ROOT,input=json.dumps({'rf':rf,'profile':profile}).encode()))
 print('Calibration status',correction['status'],flush=True);assert correction['status']=='NUMERICAL_ELASTIC_GAIN_APPLIED'
 peak=int(np.argmax(rf['envelope_displacement_m']));assert correction['supported'][peak], 'Dominant peak outside calibration range'
 sample={**pose,'signal_model':rf['model'],'elastic_3d_rf':rf,'indication_snapshot':copy.deepcopy(c['indications']),'source_language':'FR','probe':copy.deepcopy(c['mwb']),'gain_db':0,'calibration_id':profile['id'],'attempted_calibration_id':profile['id'],'calibration_analysis':correction,'status':'MECHANICAL_3D_NUMERICAL_GAIN_APPLIED','gate':'A','gate_bounds':{'start':0,'end':30,'threshold':.01},'echo_events':[]}
 c['manual_scan']['samples']=[sample];c['manual_scan']['gates']=[{'start':0,'end':30,'threshold':.01}]*3
 planning_case={k:c[k] for k in ['geometry','joint','joint_profiles','mwb','scan_zones','scan_plan','indications']};planning_case['scan_plan']={k:v for k,v in c['scan_plan'].items() if k!='points'}
 plan=build(planning_case);plan['source_case']=planning_case;plan['target_audit']=audit(planning_case);assert plan['target_audit']['indications'][0]['inside_declared_loft_proxy']
 plan['source_fingerprint']=hashlib.sha256(json.dumps(planning_case,sort_keys=True).encode()).hexdigest();plan['planner_revision']=hashlib.sha256((ROOT/'scan_band_geometry.py').read_bytes()+(ROOT/'coverage_geometry.py').read_bytes()).hexdigest();c['manual_scan_band_plan']=plan;c['manual_scan_band_view']={'configuration':0,'target_id':target_id,'camera':{'yaw':-.65,'pitch':.25,'zoom':1}}
 c['test_case_note']='SYNTHETIC_WELD_GUIDANCE_DEMO: one planar flaw in the represented weld proxy; four numerical SDH references. Full weld coverage and secondary-pipe firing are not demonstrated. Main-cylinder RF supports a selected one- or three-reflection family, not a complete wall series.'
 c['training_provenance']={'type':'SYNTHETIC_WELD_GUIDANCE_CASE','measured':False,'target_id':target_id,'inside_weld_proxy':True,'RF_peak_within_calibration_range':True,'complete_volume_coverage_proven':False}
 path=ROOT/'assets/BYTE_NDT_WELD_GUIDANCE_DEMO.json';path.write_text(json.dumps(c,ensure_ascii=False,separators=(',',':')))
 print(path.name,path.stat().st_size,'RF peak time',rf['time_us'][peak],'pm',max(rf['envelope_displacement_m'])*1e12,flush=True)
if __name__=='__main__':main()
