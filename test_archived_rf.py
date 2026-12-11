"""Read-only operator waveform views, with the user's private upload kept outside Git."""
import json,re,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from front_ui import operator_front

if len(sys.argv)<2:raise SystemExit('Usage: python test_archived_rf.py /path/to/six-point-dossier.json [standalone-viewer.html]')
uploaded=Path(sys.argv[1])
data=json.loads(uploaded.read_text());data['manual_resume']=True
root=Path('assets');base=(root/'OUVRIR_TWIN_MANUEL_FR.html').read_text()
encoded=json.dumps(data,ensure_ascii=True).replace('<','\\u003c')
base=re.sub(r'/\*CONFIG_START\*/.*?/\*CONFIG_END\*/',lambda m:'/*CONFIG_START*/'+encoded+'/*CONFIG_END*/',base,count=1,flags=re.S)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1600,'height':1150});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_content(operator_front(base,(root/'MANUEL_TWIN_MANUEL_FR_EN.html').read_text()),wait_until='domcontentloaded')
 f=page.frames[1];f.wait_for_function('!!window.BYTE_NDT?.manualExam',timeout=90000);f.locator('#stepButton_report').click()
 assert f.locator('#reviewPoint option').count()==6
 before=f.evaluate('JSON.stringify(samples)');pose=f.evaluate('JSON.stringify({az,z,heading})')
 for mode in ('rf','rectified','envelope'):
  f.locator('#archivedRFMode').select_option(mode)
  for i in range(6):f.locator('#reviewPoint').select_option(str(i))
 f.locator('#archivedRFRange').select_option('10');f.locator('#archivedRFWindow').select_option('gate')
 assert f.evaluate('JSON.stringify(samples)')==before
 assert f.evaluate('JSON.stringify({az,z,heading})')==pose
 f.locator('#archivedRFWindow').select_option('echo');f.locator('#archivedRFMode').select_option('rf');f.locator('#reviewPoint').select_option('0')
 f.locator('#recordReview').scroll_into_view_if_needed();page.screenshot(path='/tmp/ARCHIVED_RF_OPERATOR.png')
 assert not errors,errors
 # Standalone viewer: no uploaded engine, no acoustic worker needed.
 if len(sys.argv)<3:
  print('PASS 6 archived points: RF/rectified/envelope, time/amplitude controls, immutable samples/pose');b.close();raise SystemExit(0)
 page.set_content(Path(sys.argv[2]).read_text(),wait_until='domcontentloaded')
 assert page.locator('#point option').count()==6
 page.locator('#archivedRFMode').select_option('rf');page.locator('#next').click();assert page.locator('#point').input_value()=='1'
 page.locator('#en').click();assert page.locator('#archivedRFMode option').nth(1).inner_text()=='Signed RF'
 assert not errors,errors
 print('PASS 6 archived points: RF/rectified/envelope, time/amplitude controls, immutable samples/pose, standalone bilingual viewer')
 b.close()
