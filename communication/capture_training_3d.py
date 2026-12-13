"""Capture a scripted sequence of genuinely recalculated poses; no user dossier."""
import asyncio,json,time
from pathlib import Path
from playwright.async_api import async_playwright
OUT=Path('/workspace/exports/BYTE_NDT_FORMATION_FR_EN_2026-12-13')
async def main():
 OUT.mkdir(exist_ok=True,parents=True)
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  page=await browser.new_page(viewport={'width':1550,'height':1150})
  await page.goto('http://127.0.0.1:8510')
  await page.get_by_role('button',name='Ouvrir le cas de test — RF et profil SDH / Open test case — RF and SDH profile').click()
  for _ in range(240):
   f=next((x for x in page.frames if x.name=='twinFrame'),None)
   try:
    if f and await f.evaluate('!!BYTE_NDT.elasticCalibration && BYTE_NDT.elasticOperator.active && samples.length===1'):break
   except Exception:pass
   await page.wait_for_timeout(250)
  else:raise RuntimeError('No training frame')
  await f.evaluate("samples.length=0;trail.length=0;BYTE_NDT.manualWorkflow.show('scan');draw()")
  log=[]
  for i,z in enumerate([-105,-103,-101,-100,-99,-97]):
   start=time.monotonic()
   await f.evaluate('(z)=>BYTE_NDT.manualExam.setPose({azimuth_deg:-50,z_mm:z,heading_deg:0})',z)
   state=await f.evaluate('BYTE_NDT.manualExam.getState()')
   assert state['elastic_3d']['recordable'],state
   await f.evaluate('BYTE_NDT.manualExam.record()')
   rf=await f.evaluate('BYTE_NDT.manualExam.getRF()')
   log.append({'point':i+1,'z_mm':z,'elapsed_s':time.monotonic()-start,'raw_peak_pm':max(abs(x) for x in rf['rf_displacement_m'])*1e12,'correction':state['correction']})
   await f.locator('#operatorDesk').screenshot(path=str(OUT/f'pose_{i+1:02}.png'))
   print(log[-1],flush=True)
  payload=await f.evaluate('nozzleSnapshot()')
  payload['training_provenance']={'type':'SYNTHETIC_COMPUTED_POSE_SEQUENCE','experimental':False,'scripted':True,'user_dossier':False,'positions':log}
  (OUT/'SEQUENCE_FORMATION_6_POINTS.json').write_text(json.dumps(payload,ensure_ascii=False))
  await f.evaluate("BYTE_NDT.manualWorkflow.show('report')")
  await f.locator('#recordReview').screenshot(path=str(OUT/'review.png'))
  (OUT/'SEQUENCE_CHECKS.json').write_text(json.dumps({'points':log,'count':len(payload['manual_scan']['samples'])},indent=2))
  await browser.close()
if __name__=='__main__':asyncio.run(main())
