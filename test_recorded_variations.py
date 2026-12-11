"""One-factor variations at the strongest compatible archived point."""
import json,re,sys,math
from pathlib import Path
from playwright.sync_api import sync_playwright
from front_ui import operator_front
if len(sys.argv)<2:raise SystemExit('Usage: python test_recorded_variations.py dossier.json [results.json]')
data=json.loads(Path(sys.argv[1]).read_text());data['manual_resume']=True
root=Path('assets');base=(root/'OUVRIR_TWIN_MANUEL_FR.html').read_text();encoded=json.dumps(data,ensure_ascii=True).replace('<','\\u003c')
base=re.sub(r'/\*CONFIG_START\*/.*?/\*CONFIG_END\*/',lambda m:'/*CONFIG_START*/'+encoded+'/*CONFIG_END*/',base,count=1,flags=re.S)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1500,'height':1150});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_content(operator_front(base,(root/'MANUEL_TWIN_MANUEL_FR_EN.html').read_text()),wait_until='domcontentloaded');f=page.frames[1]
 f.wait_for_function('!!window.BYTE_NDT?.manualExam?.compareRecordedPose',timeout=90000);f.locator('#stepButton_report').click()
 saved=f.evaluate('JSON.stringify(samples)');f.locator('#compareRecordedMaximum').click()
 f.wait_for_function('!!livingEdit.reference',timeout=90000)
 ref=f.evaluate('livingEdit.reference');assert ref['inputs']['pose']['z_mm']==-98
 assert f.locator('#variationRFComparison').is_visible()
 baseline=ref['events'][0];rows=[]
 for key,value in [('length_mm',8),('orientation_deg',5),('normal_tilt_deg',50),('roll_deg',15)]:
  f.locator('#living_'+key).fill(str(value));f.locator('#livingApply').click()
  f.wait_for_function('!scatteringState().pending && !scatteringState().preview',timeout=90000)
  event=f.evaluate('scatteringState().events[0]');pose=f.evaluate('({az,z,heading})')
  assert pose=={'az':-50,'z':-98,'heading':0}
  rows.append(dict(parameter=key,value=value,reference_amplitude=baseline['amp'],variant_amplitude=event['amp'],delta_db=20*math.log10(event['amp']/baseline['amp']),delta_time_us=event['t']-baseline['t']))
  f.locator('#livingRestore').click();f.wait_for_function('!scatteringState().pending && !scatteringState().preview',timeout=90000)
  restored=f.evaluate('scatteringState().events[0]');assert abs(restored['amp']-baseline['amp'])<1e-12;assert abs(restored['t']-baseline['t'])<1e-12
 f.locator('#variationRFMode').select_option('rf');f.locator('#livingControls').scroll_into_view_if_needed();page.screenshot(path='/tmp/VARIATIONS_SAME_POSE.png')
 assert f.evaluate('JSON.stringify(samples)')==saved
 assert not errors,errors
 if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps({'scope':'Scalar direct-path numerical comparisons; not independent physical validation','reference_point':5,'pose':ref['inputs']['pose'],'results':rows},indent=2))
 print(json.dumps(rows,ensure_ascii=False,indent=2));print('PASS: strongest saved pose, independent length/3-angle variants, exact restoration, archived points immutable')
 b.close()
