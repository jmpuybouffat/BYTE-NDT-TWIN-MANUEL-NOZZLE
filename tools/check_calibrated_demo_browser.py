"""One-click delivered case: immediate corrected replay and live raw/corrected RF."""
import asyncio,os
from playwright.async_api import async_playwright
async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  page=await browser.new_page(viewport={'width':1550,'height':1150});errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  await page.goto(os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8510'))
  label='Ouvrir le cas de test — RF et profil SDH / Open test case — RF and SDH profile'
  for _ in range(120):
   root=None
   for f in page.frames:
    if await f.get_by_role('button',name=label).count():root=f;break
   if root:break
   await page.wait_for_timeout(500)
  else:raise AssertionError('App root not found, including hosted Streamlit frame')
  await root.get_by_role('button',name=label).click()
  for _ in range(160):
   frame=next((f for f in page.frames if f.name=='twinFrame'),None)
   try:
    if frame and await frame.evaluate('!!BYTE_NDT.elasticCalibration && BYTE_NDT.elasticOperator.active && samples.length===1 && !!samples[0].calibration_analysis'):break
   except Exception:pass
   await page.wait_for_timeout(250)
  else:raise AssertionError(errors)
  await frame.wait_for_function("document.getElementById('archivedRFCorrection').value==='CORRECTED'")
  assert await frame.evaluate('samples[0].calibration_analysis.status')=='NUMERICAL_ELASTIC_GAIN_APPLIED'
  await frame.locator('#recordReview').screenshot(path='/workspace/exports/calibrated_demo_review.png')
  await frame.evaluate('BYTE_NDT.manualExam.setPose({azimuth_deg:-50,z_mm:-99,heading_deg:0})')
  state=await frame.evaluate('BYTE_NDT.manualExam.getState()')
  assert state['correction']=='NUMERICAL_ELASTIC_GAIN_APPLIED',state
  await frame.evaluate("BYTE_NDT.manualWorkflow.show('scan')")
  await frame.locator('#operatorDesk').screenshot(path='/workspace/exports/calibrated_demo_operator.png')
  assert not errors,errors
  print('PASS one-click case, corrected archive and live calibrated scan',flush=True)
  await browser.close()
if __name__=='__main__':asyncio.run(main())
