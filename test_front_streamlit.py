import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1600,'height':1150});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8510'),wait_until='domcontentloaded');page.wait_for_selector('iframe',timeout=60000)
 page.wait_for_function("Array.from(document.querySelectorAll('iframe')).length>0");page.wait_for_timeout(1500);outer=next(f for f in page.frames if f.name=='shell');outer.wait_for_selector('#frontEN',timeout=90000);frame=outer.locator('#twinFrame').element_handle().content_frame();frame.wait_for_function('!!window.BYTE_NDT?.uiHandoff',timeout=90000)
 assert 'Formation et étude' in page.inner_text('body')
 frame.locator('#stepButton_scan').click();frame.wait_for_function('!scatteringState().pending',timeout=90000);frame.locator('#record').click();data=json.loads(frame.evaluate('JSON.stringify(nozzleSnapshot())'))
 outer.locator('#frontEN').click();frame=outer.locator('#twinFrame').element_handle().content_frame();frame.wait_for_function('C.language==="EN" && !!window.BYTE_NDT?.uiHandoff',timeout=90000);assert frame.evaluate('samples.length')==1
 outer.locator('#frontHelp').click();assert outer.locator('#guidePane').is_visible();assert frame.evaluate('samples.length')==1
 with page.expect_download() as dl:outer.locator('#frontDownload').click()
 assert 'Training' in Path(dl.value.path()).read_text()
 outer.locator('#frontCloseHelp').click();assert not outer.locator('#guidePane').is_visible()
 page.get_by_text('Reprendre un dossier JSON / Resume an examination JSON',exact=True).click();page.locator('input[type=file]').first.set_input_files({'name':'test_exam.json','mimeType':'application/json','buffer':json.dumps(data).encode()});page.get_by_role('button',name='Reprendre ce dossier / Resume this dossier').click();page.wait_for_timeout(1500)
 for attempt in range(80):
  try:
   outer=next(f for f in page.frames if f.locator('#frontEN').count())
   frame=outer.locator('#twinFrame').element_handle().content_frame()
   if frame.evaluate('typeof C!=="undefined" && C.language==="EN" && !!window.BYTE_NDT?.uiHandoff && samples.length===1'):break
  except Exception:pass
  page.wait_for_timeout(250)
 else:raise AssertionError('Recovered twin not ready in preferred language')
 assert frame.evaluate('samples.length')==1
 assert not errors,errors;page.screenshot(path='/tmp/STREAMLIT_DIRECT_FR_EN_HELP.png',full_page=False);print('PASS Streamlit direct language switch preserves point; guide opens/downloads without reset; dossier recovery retains preferred language')
 b.close()
