import asyncio,json,os
from pathlib import Path
from playwright.async_api import async_playwright
OUT=Path('/workspace/exports');REPORT=OUT/'STREAMLIT_LIVE_SECTION_CHECKS.json'
async def main():
 checks=[]
 async with async_playwright() as p:
  b=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await b.new_page(ignore_https_errors=True,viewport={'width':1550,'height':1400});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  await page.goto(os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8511'))
  label='Ouvrir le cas de test — RF et profil SDH / Open test case — RF and SDH profile'
  for _ in range(160):
   root=next((x for x in page.frames if False),None)
   for ff in page.frames:
    if await ff.get_by_role('button',name=label).count():root=ff;break
   if root:break
   await page.wait_for_timeout(500)
  assert root,'App unavailable'
  await root.get_by_role('button',name=label).click()
  for _ in range(160):
   f=next((x for x in page.frames if x.name=='twinFrame'),None)
   try:
    if f and await f.evaluate('!!BYTE_NDT.elasticOperator?.active && !!window.ElasticSection'):break
   except Exception:pass
   await page.wait_for_timeout(250)
  else:
   print('ERRORS',errors,flush=True)
   for ff in page.frames:
    try:print(ff.name,await ff.evaluate('({section:!!window.ElasticSection,operator:!!window.BYTE_NDT?.elasticOperator,details:!!document.getElementById("elasticBeamSection")})'),flush=True)
    except Exception:pass
   raise AssertionError('New section unavailable')
  await f.evaluate("BYTE_NDT.manualWorkflow.show('scan');document.getElementById('elasticBeamSection').open=true")
  for pose in [dict(azimuth_deg=-50,z_mm=-100,heading_deg=0),dict(azimuth_deg=-49.5,z_mm=-100,heading_deg=0),dict(azimuth_deg=-50,z_mm=-100,heading_deg=5)]:
   previous=await f.evaluate('samples.length')
   await f.evaluate('(p)=>BYTE_NDT.manualExam.streamPose(p)',pose)
   pending=await f.evaluate("({pose:document.getElementById('elasticBeamSectionCanvas').dataset.pose,disabled:document.getElementById('record').disabled})")
   assert pending['pose']=='' and pending['disabled'],pending
   await f.evaluate('(p)=>BYTE_NDT.manualExam.setPose(p)',pose)
   info=await f.evaluate("(()=>{const c=document.getElementById('elasticBeamSectionCanvas');return {pose:JSON.parse(c.dataset.pose),off:Number(c.dataset.offPlaneMm),paths:JSON.parse(c.dataset.paths),rf:BYTE_NDT.manualExam.getRF().pose,n:samples.length}})()")
   assert info['pose']==info['rf']==pose,info
   assert info['n']==previous
   assert info['paths']['L'] and info['paths']['T']
   await f.locator('#record').click();assert await f.evaluate('samples.length')==previous+1
   assert await f.evaluate('samples.at(-1).elastic_3d_rf.pose')==pose
   checks.append(info);print('PASS synchronized pose/section/RF and explicit recording',pose,flush=True)
  await f.locator('#operatorDesk').screenshot(path=str(OUT/'STREAMLIT_LIVE_BEAM_SECTION.png'))
  await f.evaluate("BYTE_NDT.manualWorkflow.show('report')")
  for i in [1,2,3]:
   await f.locator('#reviewPoint').select_option(str(i));text=await f.locator('#reviewMeta').inner_text();assert 'ARCHIVE' in text or 'Archive' in text
  await f.locator('#recordReview').screenshot(path=str(OUT/'STREAMLIT_SECTION_ARCHIVE_REVIEW.png'))
  shell=next(x for x in page.frames if x.name=='shell');await shell.locator('#frontEN').click();await page.wait_for_timeout(1800);f=next(x for x in page.frames if x.name=='twinFrame')
  assert await f.evaluate('samples.length')==4
  assert await f.locator('#elasticBeamSection summary').inner_text()=='RF-linked section — trainer aid'
  assert not errors,errors
  REPORT.write_text(json.dumps({'local_streamlit':True,'public_streamlit_verified':'streamlit.app' in os.environ.get('BYTE_NDT_TEST_URL',''),'three_motion_checks':checks,'records':4,'language_preserves_records':True,'page_errors':errors,'scope':'Central direct geometric paths, beam-plane projection; off-plane distance explicit; not full weld coverage'},indent=2));await b.close()
 print('PASS archive selection, FR/EN and no browser errors',flush=True)
if __name__=='__main__':asyncio.run(main())
