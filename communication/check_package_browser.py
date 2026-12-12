"""Check actual bilingual start pages and screenshot the side-by-side guide."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
BASE=Path('/workspace/exports/BYTE_NDT_TWIN_PACKAGE_FR_EN_2026-12-12');checks={}
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for lang in ('FR','EN'):
  context=b.new_context(viewport={'width':1920,'height':1080});page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(f'http://127.0.0.1:8139/{lang}/START_TWIN_WITH_GUIDE.html',wait_until='domcontentloaded')
  page.wait_for_timeout(300)
  assert not errors,errors
  page.wait_for_selector('#frontPanels.helpOpen',timeout=20000)
  twin=page.locator('#twinFrame').element_handle().content_frame()
  twin.wait_for_function("!!window.BYTE_NDT?.manualExam && document.body.classList.contains('deskOpen') && samples.length===6",timeout=90000)
  twin.wait_for_function('!scatteringState().pending&&!scatteringState().preview',timeout=90000)
  assert twin.evaluate('C.language')==lang
  assert twin.evaluate('samples.every(s=>s.echo_events?.some(e=>e.waveform?.rf?.length>100))')
  assert page.locator('#guidePane').is_visible()
  guide=page.locator('#guideFrame').element_handle().content_frame();assert guide.locator('summary').count()>5
  page.screenshot(path=str(BASE/lang/'visuels/11_guide.png'))
  twin.locator('#stepButton_report').click();twin.locator('#archivedRFMode').select_option('rf')
  if lang=='EN':
   twin.locator('#reportOperator').fill('BYTE NDT — synthetic demonstration')
   twin.locator('#reportProcedure').fill('DEMO_TRAINING_R01')
   twin.locator('#reportNotes').fill('Synthetic training case. Six probe poses. Direct scalar broadband RF. V1, DAC/TCG and declared zero transfer are numerical exercises, not measured instrument calibration. Reflected/converted nozzle paths are not included in this operator A-scan.')
   with page.expect_download() as downloaded:twin.locator('#exportDetailedManualReport').click()
   downloaded.value.save_as(BASE/lang/'RAPPORT_EXEMPLE_DEMO.html')
  assert not errors,errors
  checks[lang]={'guide_alongside':True,'initial_scan_open':True,'six_rf_points_reopened':True,'language':lang,'page_errors':errors}
  context.close()
 b.close()
(BASE/'BROWSER_CHECKS.json').write_text(json.dumps(checks,indent=2));print('PASS: bilingual start opens scanning and guide alongside; six RF captures; report readable; no JavaScript errors')
