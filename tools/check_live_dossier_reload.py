"""UI revision keeps the loaded browser examination, pose, profile and draft."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from front_ui import operator_front
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));body=operator_front(Path('assets/OUVRIR_TWIN_MANUEL_FR.html').read_text(),Path('assets/MANUEL_TWIN_MANUEL_FR_EN.html').read_text())
 page.set_content(Path('elastic_component/index.html').read_text());page.evaluate("h=>window.postMessage({type:'streamlit:render',args:{html:h,document_key:'server-case-A',configuration:{active:false}}},'*')",body)
 for _ in range(120):
  f=next((x for x in page.frames if x.name=='twinFrame'),None)
  try:
   if f and f.evaluate('!!window.BYTE_NDT?.uiHandoff'):break
  except Exception:pass
  page.wait_for_timeout(250)
 else:raise AssertionError(errors or 'initial document unavailable')
 shell=next(x for x in page.frames if x.name=='shell');shell.locator('#frontLoadFile').set_input_files(os.environ.get('BYTE_NDT_RELOAD_DOSSIER','assets/BYTE_NDT_MANUAL_CALIBRATED_DEMO.json'))
 for _ in range(160):
  f=next((x for x in page.frames if x.name=='twinFrame'),None)
  try:
   if f and f.evaluate("typeof samples!=='undefined' && samples.length>0 && !!BYTE_NDT.uiHandoff"):break
  except Exception:pass
  page.wait_for_timeout(250)
 else:raise AssertionError(errors or 'native import unavailable')
 page.wait_for_timeout(600);f=next(x for x in page.frames if x.name=='twinFrame');f.evaluate("BYTE_NDT.manualWorkflow.show('prepare');document.getElementById('manualAuthor').value='Unsaved draft retained';window.reloadSentinel='LIVE_DOSSIER'")
 before=f.evaluate("JSON.stringify({samples,profile:C.elastic_calibration_session,access:C.manual_scan.active_surface,geometry:C.geometry})")
 page.evaluate("h=>window.postMessage({type:'streamlit:render',args:{html:h+'<!-- updated UI -->',document_key:'server-case-A',configuration:{active:false,front_revision:'new-ui'}}},'*')",body);page.wait_for_timeout(700)
 f=next(x for x in page.frames if x.name=='twinFrame');assert f.evaluate('window.reloadSentinel')=='LIVE_DOSSIER';assert f.locator('#manualAuthor').input_value()=='Unsaved draft retained';assert f.evaluate("JSON.stringify({samples,profile:C.elastic_calibration_session,access:C.manual_scan.active_surface,geometry:C.geometry})")==before;assert not errors,errors
 print('PASS native dossier, stored RF, calibration, selected access and unsaved draft survive UI revision; no iframe reload');b.close()
