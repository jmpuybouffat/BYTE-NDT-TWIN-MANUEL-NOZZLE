"""One visible step-4 button enables both engine flags without losing browser data."""
import os
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(ignore_https_errors=True,viewport={'width':1500,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8521'),wait_until='domcontentloaded',timeout=90000)
 twin=None
 for _ in range(160):
  twin=next((f for f in page.frames if f.name=='twinFrame'),None)
  try:
   if twin and twin.evaluate('!!window.BYTE_NDT?.elasticV1'):break
  except Exception:pass
  page.wait_for_timeout(500)
 else:raise AssertionError(errors or 'V1 script missing')
 twin.evaluate("BYTE_NDT.manualWorkflow.show('v1');window.activationSentinel='PRESERVE_LIVE_DOCUMENT'")
 twin.locator('#ev1Enable').wait_for(state='visible');assert twin.locator('#ev1Compute').is_hidden()
 before=twin.evaluate('JSON.stringify({samples,profile:C.elastic_calibration_session||null,probe:C.mwb})')
 twin.locator('#ev1Enable').click()
 twin.wait_for_function('C.elastic_3d_configuration?.active && C.elastic_3d_configuration?.v1_elastic',timeout=90000)
 assert twin.locator('#ev1Compute').is_visible()
 assert twin.locator('#elasticV1Entry').is_hidden()
 assert twin.evaluate('activationSentinel')=='PRESERVE_LIVE_DOCUMENT'
 assert twin.evaluate('JSON.stringify({samples,profile:C.elastic_calibration_session||null,probe:C.mwb})')==before
 assert not twin.evaluate('BYTE_NDT.elasticV1.getState().pending'),'activation should not start a calculation'
 assert not errors,errors
 print('PASS step-4 direct activation, both flags, calculate button visible, no iframe reload, no automatic RF, dossier preserved',flush=True)
 b.close()
