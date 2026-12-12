"""Live 3D operator workflow: run Streamlit on port 8510 before this check."""
import asyncio,json,hashlib,os
from pathlib import Path
from playwright.async_api import async_playwright
async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
  page=await browser.new_page(viewport={'width':1550,'height':1150});errors=[]
  page.on('pageerror',lambda e: errors.append(str(e)))
  await page.goto(os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8510'),wait_until='domcontentloaded')
  await page.get_by_text('Moteur 3D avec sabot — validation / 3D wedge engine — validation',exact=True).wait_for(timeout=60000)
  for _ in range(120):
   twin=next((f for f in page.frames if f.name=='twinFrame'),None)
   try:
    if twin and await twin.evaluate('!!window.BYTE_NDT?.elasticOperator'):break
   except Exception:pass
   await page.wait_for_timeout(250)
  else:raise RuntimeError('No operator frame')
  await twin.evaluate("""()=>{C.material.VT_m_s=3240;C.mwb.frequency_MHz=4;C.mwb.refracted_angle_deg=45;Object.assign(C.indications[0],{enabled:true,diameter_mm:null,azimuth_deg:-50,z_mm:-90,depth_mm:10,length_mm:6,width_mm:3,orientation_deg:0,normal_tilt_deg:45,roll_deg:0});BYTE_NDT.manualExam.streamPose({azimuth_deg:-50,z_mm:-100,heading_deg:0});BYTE_NDT.manualWorkflow.show('scan');}""")
  await page.get_by_text('Moteur 3D avec sabot — validation / 3D wedge engine — validation',exact=True).click()
  await page.get_by_text('RF 3D direct avec sabot / Direct 3D RF with wedge',exact=True).click()
  await twin.wait_for_function('BYTE_NDT.elasticOperator.active',timeout=30000)
  print('3D activated',flush=True)
  await twin.wait_for_function('BYTE_NDT.elasticOperator.ready',timeout=900000)
  print('first RF ready',await twin.locator('#elasticOperatorStatus').inner_text(),flush=True)
  await twin.locator('#operatorDesk').screenshot(path='/workspace/exports/elastic_operator_live.png')
  await twin.locator('#record').click()
  saved=await twin.evaluate('samples.at(-1)')
  assert saved['elastic_3d_rf']['pose']['z_mm']==-100
  baseline=json.dumps(saved['elastic_3d_rf']['rf_displacement_m']);count=await twin.evaluate('samples.length')
  await twin.evaluate("BYTE_NDT.manualExam.streamPose({azimuth_deg:-50,z_mm:-100.5,heading_deg:0})")
  await twin.wait_for_function('!BYTE_NDT.elasticOperator.ready',timeout=5000)
  assert await twin.locator('#record').is_disabled()
  assert await twin.evaluate('samples.length')==count
  await twin.wait_for_function('BYTE_NDT.elasticOperator.ready',timeout=900000)
  await twin.locator('#record').click();moved=await twin.evaluate('samples.at(-1)')
  assert moved['elastic_3d_rf']['pose']['z_mm']==-100.5
  assert json.dumps(moved['elastic_3d_rf']['rf_displacement_m'])!=baseline
  await twin.evaluate("BYTE_NDT.manualExam.streamPose({azimuth_deg:-50,z_mm:-100,heading_deg:0})")
  await twin.wait_for_function('BYTE_NDT.elasticOperator.ready',timeout=900000)
  await twin.locator('#record').click();restored=await twin.evaluate('samples.at(-1)')
  assert json.dumps(restored['elastic_3d_rf']['rf_displacement_m'])==baseline
  assert json.dumps((await twin.evaluate('samples[samples.length-3]'))['elastic_3d_rf']['rf_displacement_m'])==baseline
  # Exercise real pointer events, not only the API pose command.
  await twin.locator('#grabProbe').click()
  box=await twin.locator('#top').bounding_box()
  x=box['x']+box['width']*.5;y=box['y']+box['height']*.5
  await page.mouse.move(x,y);await page.mouse.move(x+2,y-2,steps=3)
  await page.mouse.click(x+2,y-2)
  await twin.wait_for_function('!BYTE_NDT.elasticOperator.ready',timeout=5000)
  assert await twin.locator('#record').is_disabled()
  await twin.wait_for_function('BYTE_NDT.elasticOperator.ready',timeout=900000)
  await twin.locator('#record').click()
  pointer_sample=await twin.evaluate('samples.at(-1)')
  pointer_pose=await twin.evaluate('({azimuth_deg:az,z_mm:z,heading_deg:heading})')
  assert pointer_sample['elastic_3d_rf']['pose']==pointer_pose
  assert pointer_pose!={'azimuth_deg':-50,'z_mm':-100,'heading_deg':0}
  # Language switch retains physical archives and the current pose.
  shell=next(f for f in page.frames if f.name=='shell')
  await shell.locator('#frontEN').click()
  for _ in range(160):
   twin=next((f for f in page.frames if f.name=='twinFrame'),None)
   try:
    if twin and await twin.evaluate("C.language==='EN' && samples.length>=4 && !!BYTE_NDT.elasticOperator"):break
   except Exception:pass
   await page.wait_for_timeout(250)
  assert json.dumps((await twin.evaluate('samples[samples.length-4]'))['elastic_3d_rf']['rf_displacement_m'])==baseline
  archive=await twin.evaluate('BYTE_NDT.manualExam.snapshot()');assert len(archive['manual_scan']['samples'])>=4
  await twin.evaluate("BYTE_NDT.manualWorkflow.show('report')")
  await twin.locator('#reviewPoint').select_option(str(len(archive['manual_scan']['samples'])-4))
  await twin.locator('#recordReview').screenshot(path='/workspace/exports/elastic_operator_browser.png')
  print(json.dumps({'recorded':len(archive['manual_scan']['samples']),'model':saved['signal_model'],'latency_ms':saved['elastic_3d_rf']['timing']['client_elapsed_ms'],'server_seconds':saved['elastic_3d_rf']['evaluation_seconds'],'restored_exact':True,'errors':errors}),flush=True)
  Path('/tmp/elastic_operator_archive.json').write_text(json.dumps(archive))
  other=await browser.new_page(viewport={'width':1550,'height':1150})
  await other.goto(os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8510'),wait_until='domcontentloaded')
  for _ in range(160):
   shell=next((f for f in other.frames if f.name=='shell'),None)
   try:
    if shell and await shell.evaluate("typeof resumeDossier==='function' && !!twin.contentWindow.BYTE_NDT?.manualWorkflow"):break
   except Exception:pass
   await other.wait_for_timeout(250)
  await shell.evaluate('(data)=>resumeDossier(data)',archive)
  for _ in range(160):
   recovered=next((f for f in other.frames if f.name=='twinFrame'),None)
   try:
    if recovered and await recovered.evaluate('samples.length>=3'):break
   except Exception:pass
   await other.wait_for_timeout(250)
  resumed=await recovered.evaluate('samples[samples.length-4]')
  assert json.dumps(resumed['elastic_3d_rf']['rf_displacement_m'])==baseline
  await recovered.locator('#reviewPoint').select_option(str(len(archive['manual_scan']['samples'])-4))
  await recovered.locator('#recordReview').screenshot(path='/workspace/exports/elastic_operator_reopened.png')
  print('JSON reopened in fresh application; saved RF unchanged',flush=True)
  await browser.close()
asyncio.run(main())
