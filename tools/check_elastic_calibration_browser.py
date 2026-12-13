"""Calibrate -> corrected live RF -> save -> JSON restore -> corrected replay/report."""
import asyncio,json,os
from pathlib import Path
from playwright.async_api import async_playwright

async def main():
 root=Path(__file__).resolve().parents[1]
 data=json.loads((root/'assets/BYTE_NDT_MANUAL_WALL_3D_DEMO.json').read_text())
 data['elastic_3d_configuration']['inner_wall_reflection']=False
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  page=await browser.new_page(viewport={'width':1550,'height':1150});errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  await page.goto(os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8510'))
  async def load(payload):
   await page.get_by_text('Reprendre un dossier JSON / Resume an examination JSON',exact=True).click() if not await page.get_by_role('button',name='Reprendre ce dossier / Resume this dossier',include_hidden=True).is_visible() else None
   await page.locator('input[type=file]').first.set_input_files({'name':'elastic_calibration.json','mimeType':'application/json','buffer':json.dumps(payload).encode()})
   await page.get_by_role('button',name='Reprendre ce dossier / Resume this dossier').click()
   for _ in range(160):
    frame=next((f for f in page.frames if f.name=='twinFrame'),None)
    try:
     if frame and await frame.evaluate('!!BYTE_NDT.elasticCalibration && BYTE_NDT.elasticOperator.active'):return frame
    except Exception:pass
    await page.wait_for_timeout(250)
   print('DEBUG BODY', (await page.locator('body').inner_text())[-1800:],flush=True)
   for f in page.frames:
    try: print('DEBUG FRAME',f.name,await f.evaluate('({cal:!!window.BYTE_NDT?.elasticCalibration,active:window.BYTE_NDT?.elasticOperator?.active,hasPanel:!!document.getElementById("elasticCalibrationPanel")})'),flush=True)
    except Exception:pass
   raise AssertionError('Elastic calibration UI unavailable: '+str(errors))
  frame=await load(data)
  before=await frame.evaluate('JSON.stringify(samples)')
  assert not await frame.evaluate('BYTE_NDT.elasticOperator.ready')
  print('PASS calibration starts before live scanning',flush=True)
  await frame.evaluate("BYTE_NDT.manualWorkflow.show('dac')")
  await frame.locator('#elasticComputeReferences').click()
  await frame.wait_for_function('!BYTE_NDT.elasticCalibration.busy',timeout=900000)
  assert await frame.evaluate('C.elastic_calibration_session?.references.length')==3,await frame.locator('#elasticCalibrationStatus').inner_text()
  print('PASS three computed elastic SDH references',flush=True)
  await frame.locator('#elasticApplyCalibration').click()
  assert await frame.evaluate('C.elastic_calibration_session.active')
  await frame.evaluate('BYTE_NDT.manualExam.setPose({azimuth_deg:-50,z_mm:-100,heading_deg:0})')
  raw=await frame.evaluate('BYTE_NDT.manualExam.getRF()')
  state=await frame.evaluate('BYTE_NDT.examinationLog.appliedState()')
  assert state['status']=='NUMERICAL_ELASTIC_GAIN_APPLIED',state
  assert state['applied_profile_id'],state
  correction=await frame.evaluate('BYTE_NDT.elasticCalibration.apply(BYTE_NDT.manualExam.getRF())')
  assert any(correction['supported']) and not all(correction['supported'])
  assert any(v is None for v in correction['rf_displacement_m'])
  current=await frame.evaluate('BYTE_NDT.manualExam.getRF()')
  assert current['rf_displacement_m']==raw['rf_displacement_m']
  gain_check=await frame.evaluate("(()=>{const rf=BYTE_NDT.manualExam.getRF(),a=BYTE_NDT.elasticCalibration.apply(rf);document.getElementById('gain').value='6';BYTE_NDT.elasticOperator.refresh();const b=BYTE_NDT.elasticCalibration.apply(rf);document.getElementById('gain').value='0';BYTE_NDT.elasticOperator.refresh();const i=a.supported.findIndex(Boolean);return {ratio:b.rf_displacement_m[i]/a.rf_displacement_m[i],same:JSON.stringify(rf.rf_displacement_m)===JSON.stringify(BYTE_NDT.manualExam.getRF().rf_displacement_m)};})()")
  assert abs(gain_check['ratio']-10**(6/20))<1e-10 and gain_check['same']
  print('PASS examination gain changes corrected display only',flush=True)
  assert await frame.evaluate('JSON.stringify(samples)')==before
  # Compatibility guard must refuse a changed probe identity without editing raw.
  assert await frame.evaluate("(()=>{const r=BYTE_NDT.manualExam.getRF();r.probe.probe_id='OTHER';return BYTE_NDT.elasticCalibration.apply(r).status;})()")=='PROBE_MISMATCH'
  await frame.evaluate("BYTE_NDT.manualWorkflow.show('scan')")
  await frame.evaluate('BYTE_NDT.manualExam.setPose({azimuth_deg:-50,z_mm:-99,heading_deg:0})')
  moved=await frame.evaluate('BYTE_NDT.manualExam.getRF()')
  assert moved['rf_displacement_m']!=raw['rf_displacement_m']
  raw=moved
  assert await frame.evaluate('BYTE_NDT.manualExam.getState().correction')=='NUMERICAL_ELASTIC_GAIN_APPLIED'
  print('PASS probe motion recalculates RF with active calibration',flush=True)
  await frame.locator('#elasticScale').select_option('100')
  await frame.locator('#record').click()
  saved=await frame.evaluate('samples.at(-1)')
  assert saved['calibration_id']==state['applied_profile_id']
  assert saved['elastic_3d_rf']['rf_displacement_m']==raw['rf_displacement_m']
  assert saved['calibration_analysis']['status']=='NUMERICAL_ELASTIC_GAIN_APPLIED'
  await frame.locator('#operatorDesk').screenshot(path='/workspace/exports/elastic_calibrated_operator.png')
  print('PASS calibrated live display, immutable raw and recorded correction',flush=True)
  snapshot=await frame.evaluate('BYTE_NDT.manualExam.snapshot()')
  Path('/workspace/exports/ELASTIC_CALIBRATION_TEST.json').write_text(json.dumps(snapshot))
  frame=await load(snapshot)
  await frame.evaluate("BYTE_NDT.manualWorkflow.show('report')")
  await frame.locator('#reviewPoint').select_option(str(len(snapshot['manual_scan']['samples'])-1))
  await frame.locator('#archivedRFCorrection').select_option('CORRECTED')
  recovered=await frame.evaluate('samples.at(-1)')
  assert recovered['calibration_analysis']==saved['calibration_analysis']
  assert recovered['elastic_3d_rf']['rf_displacement_m']==raw['rf_displacement_m']
  await frame.locator('#recordReview').screenshot(path='/workspace/exports/elastic_calibrated_review.png')
  profile_id=recovered['calibration_id']
  shell=next(f for f in page.frames if f.name=='shell')
  for language in ['EN','FR']:
   await shell.locator('#front'+language).click()
   for _ in range(160):
    frame=next((f for f in page.frames if f.name=='twinFrame'),None)
    try:
     if frame and await frame.evaluate('(language)=>C.language===language&&!!BYTE_NDT.elasticCalibration',language):break
    except Exception:pass
    await page.wait_for_timeout(250)
   else:raise AssertionError('Language restore failed')
   assert await frame.evaluate('samples.at(-1).calibration_id')==profile_id
   assert await frame.evaluate('C.elastic_calibration_session.active')
  print('PASS FR/EN retains calibration and recorded corrections',flush=True)
  async with page.expect_download() as download:
   await frame.locator('#exportDetailedManualReport').click()
  report=await download.value
  output='/workspace/exports/ELASTIC_CALIBRATION_REPORT.html';await report.save_as(output)
  html=Path(output).read_text()
  assert saved['calibration_id'] in html
  assert 'data:image/png' in html
  assert 'pm équivalents' in html
  assert not errors,errors
  print('PASS JSON restore, corrected replay and HTML report with saved profile',flush=True)
  await browser.close()

if __name__=='__main__':asyncio.run(main())
