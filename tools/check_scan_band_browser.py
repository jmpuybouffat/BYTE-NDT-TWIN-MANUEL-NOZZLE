import asyncio,json,os
from pathlib import Path
from playwright.async_api import async_playwright
async def main():
 async with async_playwright() as p:
  b=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await b.new_page(ignore_https_errors=True,viewport={'width':1550,'height':1300});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  await page.goto(os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8511'))
  label='Ouvrir le cas de test — RF et profil SDH / Open test case — RF and SDH profile'
  for _ in range(160):
   root=None
   for ff in page.frames:
    if await ff.get_by_role('button',name=label).count():root=ff;break
   if root:break
   await page.wait_for_timeout(500)
  assert root
  await root.get_by_role('button',name=label).click()
  for _ in range(160):
   f=next((x for x in page.frames if x.name=='twinFrame'),None)
   try:
    if f and await f.evaluate('!!document.getElementById("scanBandCompute")'):break
   except Exception:pass
   await page.wait_for_timeout(250)
  else:raise AssertionError(errors)
  await page.wait_for_timeout(1800)
  for attempt in range(5):
   try:
    f=next(x for x in page.frames if x.name=='twinFrame')
    before=await f.evaluate('JSON.stringify(samples)')
    await f.evaluate("BYTE_NDT.manualWorkflow.show('prepare')")
    await page.wait_for_timeout(800)
    f=next(x for x in page.frames if x.name=='twinFrame')
    await f.evaluate("BYTE_NDT.manualWorkflow.show('prepare');document.getElementById('scanBandCompute').click()")
    await f.wait_for_function('!!C.manual_scan_band_plan',timeout=120000)
    break
   except Exception:
    if attempt==4:
     print('Browser errors',errors,flush=True)
     raise
    await page.wait_for_timeout(1000)
  plan=await f.evaluate('C.manual_scan_band_plan');assert not await f.evaluate('BYTE_NDT.scanBandPreparation.status().stale');assert plan['sampled_targets']==576 and plan['targets_with_geometric_ray']<=576;assert not plan['complete_volume_coverage_proven'];assert plan['sampled_targets_with_accessible_ray']<576
  assert plan['target_audit']['indications'][0]['status']=='OUTSIDE_PROXY'
  assert await f.evaluate('JSON.stringify(samples)')==before
  await f.locator('#scanBandConfig').select_option('17')
  await f.locator('#scanBandPreparation').screenshot(path='/workspace/exports/STREAMLIT_SCAN_BAND_PREPARATION.png')
  async with page.expect_download() as dl:await f.locator('#scanBandExport').click()
  await (await dl.value).save_as('/workspace/exports/STREAMLIT_SCAN_BAND_PREPARATION.json')
  async with page.expect_download() as dl:
   await f.evaluate("BYTE_NDT.manualWorkflow.show('report')");await f.locator('#exportDetailedManualReport').click()
  report=await (await dl.value).path();text=Path(report).read_text();assert 'complete_volume_coverage_proven' in text and 'false' in text
  Path('/workspace/exports/STREAMLIT_SCAN_BAND_REPORT.html').write_text(text)
  shell=next(x for x in page.frames if x.name=='shell');await shell.locator('#frontEN').click();await page.wait_for_timeout(1800);f=next(x for x in page.frames if x.name=='twinFrame')
  assert await f.evaluate('C.manual_scan_band_plan.sampled_targets')==576
  assert not await f.evaluate('BYTE_NDT.scanBandPreparation.status().stale')
  await f.evaluate("BYTE_NDT.manualWorkflow.show('scan')")
  await f.evaluate('BYTE_NDT.manualExam.setPose({azimuth_deg:-50,z_mm:-100,heading_deg:0})')
  assert await f.evaluate('BYTE_NDT.manualExam.getState().elastic_3d.recordable')
  assert await f.evaluate('JSON.stringify(samples)')==before
  await f.evaluate('C.geometry.main_length_mm+=1');assert await f.evaluate('BYTE_NDT.scanBandPreparation.status().stale')
  assert not errors,errors
  print('PASS geometry planning, access gaps, out-of-volume flaw warning, immutable RF samples, JSON export, report and FR/EN')
  await b.close()
if __name__=='__main__':asyncio.run(main())
