"""Physical reference/length/three-angle comparisons and immutable recovery."""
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
  await page.get_by_text('Reprendre un dossier JSON / Resume an examination JSON',exact=True).click()
  await page.locator('input[type=file]').first.set_input_files({'name':'comparison.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
  await page.get_by_role('button',name='Reprendre ce dossier / Resume this dossier').click()
  for _ in range(160):
   frame=next((f for f in page.frames if f.name=='twinFrame'),None)
   try:
    if frame and await frame.evaluate('!!BYTE_NDT.physicalComparison && BYTE_NDT.elasticOperator.active && !C.elastic_3d_configuration.inner_wall_reflection'):break
   except Exception:pass
   await page.wait_for_timeout(250)
  else:
   print('DEBUG',errors,flush=True)
   for f in page.frames:
    try: print(f.name,await f.evaluate('({comparison:!!window.BYTE_NDT?.physicalComparison,elastic:window.BYTE_NDT?.elasticOperator?.active,body:document.body.innerText.slice(-1500)})'),flush=True)
    except Exception as e: print(str(e),flush=True)
   raise AssertionError('Physical comparison module unavailable')
  assert await frame.evaluate('!!BYTE_NDT.examinationLog')
  assert await frame.evaluate('BYTE_NDT.examinationLog.appliedState().applied_profile_id') is None
  journal_check=await frame.evaluate("""()=>{
   const saved=C.calibration_session;
   C.calibration_session={id:'TEST_SCALAR_PROFILE',origin:'VIRTUAL_SCALAR_SDH',apply_to_synthetic_scan:true};
   const state=BYTE_NDT.examinationLog.appliedState();
   const first=BYTE_NDT.examinationLog.append('TEST_PROFILE_VERSION');
   C.calibration_session.id='TEST_CHANGED_PROFILE';
   const second=BYTE_NDT.examinationLog.append('TEST_PROFILE_VERSION');
   const log=BYTE_NDT.examinationLog.snapshot();
   C.calibration_session=saved;
   return {state,distinct:first.profile_reference!==second.profile_reference,
    original:log.profiles[first.profile_reference].id};
  }""")
  assert journal_check['state']['applied_profile_id'] is None
  assert journal_check['state']['status']=='PROFILE_NOT_APPLIED_TO_ELASTIC_3D_RF'
  assert journal_check['distinct'] and journal_check['original']=='TEST_SCALAR_PROFILE'
  await frame.evaluate('BYTE_NDT.manualExam.setPose({azimuth_deg:-50,z_mm:-100,heading_deg:0})')
  before=await frame.evaluate('JSON.stringify(samples)')
  await frame.evaluate("BYTE_NDT.manualWorkflow.show('flaws');document.getElementById('instructor').checked=true;draw()")
  await frame.locator('#livingFreeze').click()
  await frame.wait_for_function('!!C.elastic_3d_comparison?.reference && !BYTE_NDT.physicalComparison.busy',timeout=900000)
  reference=await frame.evaluate('C.elastic_3d_comparison.reference.rf')
  assert 'FINITE_3D' in reference['model']
  print('3D reference frozen',flush=True)
  for key,value in [('length_mm',.9),('orientation_deg',10),('normal_tilt_deg',50),('roll_deg',10)]:
   count=await frame.evaluate('C.elastic_3d_comparison.history.length')
   await frame.locator('#living_'+key).fill(str(value));await frame.locator('#livingApply').click()
   await frame.wait_for_function('(n)=>C.elastic_3d_comparison.history.length>n && !BYTE_NDT.physicalComparison.busy',arg=count,timeout=900000)
   variant=await frame.evaluate('C.elastic_3d_comparison.variant')
   assert variant['parameter']==key and variant['rf']['pose']==reference['pose']
   assert variant['rf']['rf_displacement_m']!=reference['rf_displacement_m']
   await frame.locator('#livingRestore').click()
   await frame.wait_for_function('(n)=>C.elastic_3d_comparison.history.length>n+1 && !BYTE_NDT.physicalComparison.busy',arg=count,timeout=900000)
   restored=await frame.evaluate('C.elastic_3d_comparison.variant.rf')
   assert restored['rf_displacement_m']==reference['rf_displacement_m']
   assert await frame.evaluate('JSON.stringify(samples)')==before
   print('PASS parameter and exact return:',key,flush=True)
  # A changed instrument context cannot silently enter the same comparison.
  await frame.evaluate("document.getElementById('gateEnd').value='21';document.getElementById('gateEnd').onchange?.()")
  await frame.evaluate('currentGate().end=21')
  assert await frame.evaluate("(async()=>{try{await BYTE_NDT.physicalComparison.apply();return false;}catch(e){return true;}})()")
  await frame.evaluate('currentGate().end=20')
  snapshot=await frame.evaluate('BYTE_NDT.manualExam.snapshot()')
  assert len(snapshot['elastic_3d_comparison']['history'])==8
  assert len(snapshot['acoustic_journal']['events'])>=10
  assert not errors,errors
  Path('/tmp/elastic_comparison_archive.json').write_text(json.dumps(snapshot))
  await frame.locator('#livingControls').screenshot(path='/workspace/exports/elastic_comparison_3d.png')
  print('PASS 3D length/three rotations, context guard, immutable samples and saved comparison journal',flush=True)
  await browser.close()


if __name__=='__main__':asyncio.run(main())
