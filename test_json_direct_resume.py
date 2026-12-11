import sys,json
from pathlib import Path
from playwright.sync_api import sync_playwright
from front_ui import operator_front
if len(sys.argv)<2:raise SystemExit('Usage: python test_json_direct_resume.py dossier.json')
source=Path(sys.argv[1]);original=json.loads(source.read_text())['manual_scan']['samples']
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1500,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));downloads=[];page.on('download',lambda d:downloads.append(d))
 root=Path('assets');page.set_content(operator_front((root/'OUVRIR_TWIN_MANUEL_FR.html').read_text(),(root/'MANUEL_TWIN_MANUEL_FR_EN.html').read_text()))
 f=page.frames[1];f.wait_for_function('!!window.BYTE_NDT?.manualWorkflow',timeout=90000)
 page.locator('#frontLoadFile').set_input_files(source)
 f=page.frames[1];f.wait_for_function('samples.length===6 && !document.getElementById("step_report").hidden',timeout=90000)
 assert f.evaluate('samples')==original
 assert not downloads
 f.locator('#stepButton_case').click();f.locator('#workflowResumeFile').set_input_files(source)
 f=page.frames[1];f.wait_for_function('samples.length===6 && !document.getElementById("step_report").hidden',timeout=90000)
 assert f.evaluate('samples')==original
 assert not downloads
 assert not errors,errors
 print('PASS direct JSON load from prominent toolbar and step 1; six saved points retained; report opens; no extra HTML download')
 b.close()
