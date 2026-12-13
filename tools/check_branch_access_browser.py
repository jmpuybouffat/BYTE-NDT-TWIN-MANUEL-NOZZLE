"""Same indication/calibration/dossier, second contact surface, one live RF."""
import asyncio,json,os
from pathlib import Path
from playwright.async_api import async_playwright


async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  page=await browser.new_page(ignore_https_errors=True,viewport={'width':1550,'height':1400});errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  url=os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8513');await page.goto(url)
  label='Ouvrir le cas soudure — vue et palpage guidé / Open weld case — view and guided scan'
  for _ in range(160):
   root=None
   for candidate in page.frames:
    if await candidate.get_by_role('button',name=label).count():root=candidate;break
   if root:break
   await page.wait_for_timeout(500)
  assert root;await root.get_by_role('button',name=label).click()
  for _ in range(160):
   f=next((x for x in page.frames if x.name=='twinFrame'),None)
   try:
    if f and await f.evaluate('C.indications[0]?.id==="MF_W1" && !!document.getElementById("probeAccessSurface")'):break
   except Exception:pass
   await page.wait_for_timeout(500)
  else:raise AssertionError(errors)
  await page.wait_for_timeout(1500);f=next(x for x in page.frames if x.name=='twinFrame')
  await f.evaluate("BYTE_NDT.manualWorkflow.show('prepare')")
  initial=await f.evaluate('({flaws:JSON.stringify(C.indications),geometry:JSON.stringify(C.geometry),profile:C.elastic_calibration_session.id,samples:samples.length,pose:{azimuth_deg:az,z_mm:z,heading_deg:heading}})')
  await f.locator('#probeAccessSurface').select_option('BRANCH')
  assert await f.evaluate('C.manual_scan.active_surface')=='BRANCH'
  assert await f.evaluate('C.elastic_calibration_session.id')==initial['profile']
  assert await f.evaluate('JSON.stringify(C.indications)')==initial['flaws']
  assert await f.evaluate('JSON.stringify(C.geometry)')==initial['geometry']
  old_z=await f.evaluate('z');await f.evaluate('manualNudge(0,1)');await page.wait_for_timeout(100)
  assert abs(await f.evaluate('z')-old_z-.5)<1e-8
  await f.locator('#probeAccessSurface').select_option('MAIN')
  assert await f.evaluate('({azimuth_deg:az,z_mm:z,heading_deg:heading})')==initial['pose']
  await f.locator('#probeAccessSurface').select_option('BRANCH')
  assert abs(await f.evaluate('z')-old_z-.5)<1e-8
  await f.locator('#scanBandCompute').click()
  await f.wait_for_function("C.manual_scan_band_plan?.access_surface==='BRANCH'",timeout=120000)
  assert await f.evaluate('C.manual_scan_band_plan.samples.length')==576
  assert not await f.evaluate('C.manual_scan_band_plan.complete_volume_coverage_proven')
  await f.locator('#scanBandConfig').select_option('5')
  await f.locator('#bandTarget').fill('40');await f.locator('#bandTarget').dispatch_event('change')
  route=await f.evaluate('BYTE_NDT.scanBandPreparation.selected().route')
  assert route['access_status']=='NINE_POINT_FOOTPRINT_CHECK_PASSED'
  assert await f.evaluate('BYTE_NDT.scanBandPreparation.selected().access_surface')=='BRANCH'
  await f.locator('#bandPathZoom').click()
  await f.locator('#scanBandModel').screenshot(path='/workspace/exports/BRANCH_SHARED_WELD_MODEL.png')
  await f.locator('#scanBandCut').screenshot(path='/workspace/exports/BRANCH_SHARED_WELD_CUT.png')
  await root.get_by_text('Moteur 3D avec sabot — validation / 3D wedge engine — validation',exact=True).click()
  wall=root.get_by_role('checkbox',name='Inclure une famille de trajets réfléchis (validation) / Include a reflected-path family (validation)',exact=True)
  if not await wall.is_checked():
   await wall.focus();await wall.press('Space')
  try:
   await f.wait_for_function('C.elastic_3d_configuration.inner_wall_reflection===true',timeout=60000)
  except Exception:
   print('CONFIGURATION DEBUG',{'checkbox_checked':await wall.is_checked(),'client':await f.evaluate('C.elastic_3d_configuration'),'frames':[(x.name,x.url) for x in page.frames]},flush=True)
   raise
  pose={k:route[k] for k in ('azimuth_deg','z_mm','heading_deg')}
  print('BRANCH RF REQUEST',pose,flush=True)
  accepted=await f.evaluate('(pose)=>BYTE_NDT.manualExam.setPose(pose)',pose)
  assert accepted['accepted']
  rf=await f.evaluate('BYTE_NDT.manualExam.getRF()')
  assert rf['access_surface']=='BRANCH';assert rf['pose']==pose
  assert rf['indication']['id']=='MF_W1';assert rf['ray_background']['reflected_ray_terms']>0
  assert await f.evaluate('JSON.stringify(C.indications)')==initial['flaws']
  assert await f.evaluate('BYTE_NDT.manualExam.getState().correction')=='NUMERICAL_ELASTIC_GAIN_APPLIED'
  await f.evaluate("BYTE_NDT.manualWorkflow.show('scan')")
  await f.locator('#probeFocus').click()
  await f.locator('#elasticFitRF').click()
  assert await f.locator('#elasticTimeWindow').input_value()=='ECHO'
  assert float(await f.locator('#elasticScale').input_value())<100
  assert await f.evaluate('BYTE_NDT.manualExam.getRF().pose')==pose
  await f.locator('#elasticBeamSection').evaluate('(e)=>{e.open=true}')
  await f.wait_for_function("document.getElementById('elasticBeamSectionCanvas').dataset.paths.length>0")
  await f.locator('#record').click();await page.wait_for_timeout(100)
  saved=await f.evaluate('samples.at(-1)')
  assert saved['access_surface']=='BRANCH';assert saved['elastic_3d_rf']['pose']==pose
  assert saved['calibration_id']==initial['profile']
  assert await f.evaluate('samples.length')==initial['samples']+1
  journal=await f.evaluate('C.acoustic_journal.events.at(-1)')
  assert journal['kind']=='RF_POINT_RECORDED' and journal['access_surface']=='BRANCH'
  await f.locator('#operatorDesk').screenshot(path='/workspace/exports/BRANCH_SHARED_WELD_LIVE.png')
  async with page.expect_download() as downloaded:await f.locator('#download').click()
  download=await downloaded.value;path=Path('/workspace/exports/BRANCH_SHARED_WELD_EXAMINATION.json');await download.save_as(path)
  exported=json.loads(path.read_text());assert exported['manual_scan']['active_surface']=='BRANCH'
  assert exported['manual_scan']['samples'][-1]['access_surface']=='BRANCH'
  assert 'MAIN' in exported['manual_scan_band_plans'] and 'BRANCH' in exported['manual_scan_band_plans']
  await f.evaluate("BYTE_NDT.manualWorkflow.show('report')")
  await f.locator('#reviewPoint').select_option(str(initial['samples']))
  assert 'Second tube' in await f.locator('#reviewMeta').inner_text()
  async with page.expect_download() as downloaded:await f.locator('#exportDetailedManualReport').click()
  download=await downloaded.value;path=Path('/workspace/exports/BRANCH_SHARED_WELD_REPORT.html');await download.save_as(path)
  report=path.read_text();assert 'BRANCH' in report and 'probe_pose_world' in report
  raw=json.dumps(saved['elastic_3d_rf']['rf_displacement_m'])
  shell=next(x for x in page.frames if x.name=='shell');await shell.locator('#frontEN').click()
  await page.wait_for_timeout(2000);f=next(x for x in page.frames if x.name=='twinFrame')
  assert await f.evaluate('C.manual_scan.active_surface')=='BRANCH'
  assert await f.evaluate('C.elastic_calibration_session.id')==initial['profile']
  assert json.dumps(await f.evaluate('samples.at(-1).elastic_3d_rf.rf_displacement_m'))==raw
  assert not errors,errors
  Path('/workspace/exports/BRANCH_ACCESS_BROWSER_CHECKS.json').write_text(json.dumps({'tested_url':url,'same_weld_and_indication':True,'same_calibration_profile':True,'surface_selector_and_local_motion':True,'branch_RF_recorded':True,'journal_surface_recorded':True,'two_access_plans_preserved':True,'JSON_and_HTML_export':True,'FR_EN_preserved':True,'complete_coverage_proven':False,'errors':errors},indent=2))
  print('PASS second surface, shared weld/calibration, branch RF, journal, replay, JSON/report and FR/EN',flush=True)
  await browser.close()


if __name__=='__main__':asyncio.run(main())
