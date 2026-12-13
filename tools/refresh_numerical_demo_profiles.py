"""Recalculate built-in numerical profiles/RF after an acoustic source revision.

No uploaded examination is touched. Existing saved poses, block definitions,
transfer assumptions and raw-signal values must survive the refresh.
"""
import copy
import json
import subprocess
from pathlib import Path
import numpy as np
import elastic_operator
from acoustics.operator_calibration import build

ROOT=Path(__file__).resolve().parents[1]


def main():
    for name in ('BYTE_NDT_MANUAL_CALIBRATED_DEMO.json','BYTE_NDT_WELD_GUIDANCE_DEMO.json'):
        path=ROOT/'assets'/name;c=json.loads(path.read_text());old=c['elastic_calibration_session']
        conf=c['elastic_3d_configuration'];conf.update(engine_revision=elastic_operator.SOURCE_REVISION_AT_IMPORT,wall_reflection_count=conf.get('wall_reflection_count',1))
        profile=build({'mwb':old['probe'],'material':c['material'],'block':c['manual_calibration_block']},conf,elastic_operator.SOURCE_REVISION_AT_IMPORT)
        for key in ('active','target_displacement_m','transfer'):
            if key in old:profile[key]=copy.deepcopy(old[key])
        for sample in c['manual_scan']['samples']:
            previous=sample['elastic_3d_rf'];pose={key:sample[key] for key in ('azimuth_deg','z_mm','heading_deg')}
            inp={'pose':pose,'geometry':c['geometry'],'flaw':previous['indication'],'mwb':profile['probe'],'material':c['material'],'scan_plan':c['scan_plan']}
            request={'request_id':'REFRESH_BUILTIN_NUMERICAL_DEMO','input':inp,'fingerprint':json.dumps({'input':inp,'configuration':conf})}
            rf=elastic_operator.calculate(request,conf)['rf']
            np.testing.assert_allclose(rf['time_us'],previous['time_us'],rtol=0,atol=1e-10)
            a,b=np.array(rf['rf_displacement_m']),np.array(previous['rf_displacement_m'])
            assert np.linalg.norm(a-b)<=1e-8*max(np.linalg.norm(b),1e-30),'Direct RF unexpectedly changed'
            correction=json.loads(subprocess.check_output(['node','-e',"const K=require('./engine/elastic_calibration.js');const fs=require('fs');const d=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(K.apply(d.rf,d.profile,0)));"],cwd=ROOT,input=json.dumps({'rf':rf,'profile':profile}).encode()))
            assert correction['status']=='NUMERICAL_ELASTIC_GAIN_APPLIED'
            assert correction['supported'][int(np.argmax(rf['envelope_displacement_m']))]
            sample.update(elastic_3d_rf=rf,signal_model=rf['model'],calibration_id=profile['id'],attempted_calibration_id=profile['id'],calibration_analysis=correction)
        c['elastic_calibration_session']=profile
        path.write_text(json.dumps(c,ensure_ascii=False,separators=(',',':')))
        print('PASS recalculated numerical profile, unchanged direct RF and supported peak:',name,flush=True)


if __name__=='__main__':main()
