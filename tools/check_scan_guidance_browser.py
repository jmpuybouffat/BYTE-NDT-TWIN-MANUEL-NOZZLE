import asyncio,json,os
from pathlib import Path
from playwright.async_api import async_playwright
async def main():
 async with async_playwright() as p:
  b=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await b.new_page(ignore_https_errors=True,viewport={'width':1550,'height':1400});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  await page.goto(os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8511'))
  label='Ouvrir le cas soudure — vue et palpage guidé / Open weld case — view and guided scan'
  for _ in range(160):
   root=None
   for ff in page.frames:
    if await ff.get_by_role('button',name=label).count():root=ff;break
   if root:break
   await page.wait_for_timeout(500)
  assert root;await root.get_by_role('button',name=label).click()
  for _ in range(160):
   f=next((x for x in page.frames if x.name=='twinFrame'),None)
   try:
    if f and await f.evaluate('!!document.getElementById("scanBandModel") && !!BYTE_NDT.scanBandPreparation.selected && C.indications[0]?.id==="MF_W1" && C.elastic_calibration_session?.references.length===4'):break
   except Exception:pass
   await page.wait_for_timeout(250)
  else:raise AssertionError(errors)
  for _ in range(40):
   try:
    f=next(x for x in page.frames if x.name=='twinFrame')
    await f.evaluate("BYTE_NDT.manualWorkflow.show('prepare')")
    await page.wait_for_timeout(1000)
    if f is next(x for x in page.frames if x.name=='twinFrame') and await f.evaluate('C.indications[0]?.id==="MF_W1" && C.elastic_calibration_session?.references.length===4'):break
   except Exception:pass
   await page.wait_for_timeout(250)
  else:raise AssertionError('Hosted component did not settle')
  print('READY',await f.evaluate('({stale:BYTE_NDT.scanBandPreparation.status(),refs:C.elastic_calibration_session.references.length,block:blockWorkbench.holes.length})'),flush=True)
  assert not await f.evaluate('BYTE_NDT.scanBandPreparation.status().stale')
  assert await f.evaluate('blockWorkbench.holes.length')==4
  assert await f.evaluate('blockWorkbench.thickness_mm')==65
  assert await f.evaluate('blockWorkbench.holes.at(-1).depth_mm')==60
  assert await f.evaluate('C.manual_scan_band_plan.target_audit.indications[0].inside_declared_loft_proxy')
  pose=await f.evaluate('C.manual_scan.current_pose');await f.evaluate('(p)=>BYTE_NDT.manualExam.setPose(p)',pose)
  assert await f.evaluate('BYTE_NDT.manualExam.getState().correction')=='NUMERICAL_ELASTIC_GAIN_APPLIED'
  n=await f.evaluate('samples.length');before=await f.evaluate('JSON.stringify(samples)')
  assert await f.locator('#scanBandModel').get_attribute('data-target-id')==await f.locator('#scanBandCut').get_attribute('data-target-id')
  await f.locator('#scanBandModel').screenshot(path='/workspace/exports/WELD_GUIDANCE_MODEL.png');await f.locator('#scanBandCut').screenshot(path='/workspace/exports/WELD_GUIDANCE_CUT.png')
  # Refuse the unsupported three-reflection RF route.
  await f.locator('#scanBandConfig').select_option('4');assert await f.locator('#bandStartGuide').is_disabled()
  await f.locator('#scanBandConfig').select_option('0');await f.locator('#bandFirstAccessible').click();assert not await f.locator('#bandStartGuide').is_disabled()
  assert await f.evaluate('JSON.stringify(samples)')==before
  await f.locator('#bandStartGuide').click();assert await f.locator('#bandLiveGuide').is_visible()
  assert await f.locator('#bandPrevious').is_disabled()
  assert '1 / 2' in await f.locator('#bandLiveGuideInfo').inner_text()
  assert await f.evaluate('samples.length')==n
  await f.locator('#bandGoPose').click();await f.wait_for_function("!document.getElementById('bandGoPose').disabled",timeout=600000)
  await f.wait_for_function('BYTE_NDT.elasticOperator.ready',timeout=600000)
  assert float(await f.locator('#bandLiveGuide').get_attribute('data-deviation-mm'))<1e-5
  # Normal operator gesture: move Z by 0.5 mm; no auto record.
  moved={**pose,'z_mm':pose['z_mm']+.5};await f.evaluate('(p)=>BYTE_NDT.manualExam.setPose(p)',moved)
  assert abs(float(await f.locator('#bandLiveGuide').get_attribute('data-deviation-mm'))-.5)<1e-5
  assert await f.evaluate('samples.length')==n
  await f.locator('#record').click();assert await f.evaluate('samples.length')==n+1
  record=await f.evaluate('samples.at(-1)');assert record['scan_guidance']['compatibility']=='COMPATIBLE';assert record['elastic_3d_rf']['pose']==moved
  await f.locator('#operatorDesk').screenshot(path='/workspace/exports/WELD_GUIDANCE_LIVE.png')
  oldpose=await f.evaluate('BYTE_NDT.manualExam.getRF().pose');await f.locator('#bandNext').click();assert await f.evaluate('BYTE_NDT.manualExam.getRF().pose')==oldpose
  assert await f.locator('#bandNext').is_disabled()
  assert '2 / 2' in await f.locator('#bandLiveGuideInfo').inner_text()
  shell=next(x for x in page.frames if x.name=='shell');await shell.locator('#frontEN').click();await page.wait_for_timeout(1800);f=next(x for x in page.frames if x.name=='twinFrame')
  assert await f.evaluate('samples.length')==n+1
  assert await f.locator('#bandLiveGuide').is_visible()
  assert not errors,errors
  Path('/workspace/exports/WELD_GUIDANCE_BROWSER_CHECKS.json').write_text(json.dumps({'tested_url':os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8511'),'same_target_in_3d_and_section':True,'refused_unsupported_path':True,'move_without_record':True,'position_and_heading_guidance':True,'recorded_RF_pose_matches':True,'record_context_preserved':True,'four_SDH_references_restored':True,'FR_EN_preserved':True,'coverage_proven':False,'errors':errors},indent=2))
  print('PASS operational geometry views, pose guidance, RF, explicit recording, unsupported-route guard and FR/EN',flush=True)
  await b.close()
if __name__=='__main__':asyncio.run(main())
