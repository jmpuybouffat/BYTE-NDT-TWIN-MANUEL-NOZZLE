"""Record actual browser actions, numeric moves, waits, records, export and replay."""
import asyncio,json,os,subprocess,time
from pathlib import Path
from playwright.async_api import async_playwright
OUT=Path('/workspace/exports/BYTE_NDT_FORMATION_FR_EN_2026-12-13')
os.environ['PLAYWRIGHT_BROWSERS_PATH']='/workspace/work/playwright-media'
async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for lang in os.environ.get('BYTE_NDT_VIDEO_LANGS','FR,EN').split(','):
   ctx=await browser.new_context(viewport={'width':1550,'height':1000},record_video_dir=str(OUT/'video_sources'),record_video_size={'width':1550,'height':1000},accept_downloads=True)
   page=await ctx.new_page();await page.goto('http://127.0.0.1:8510')
   await page.get_by_role('button',name='Ouvrir le cas de test — RF et profil SDH / Open test case — RF and SDH profile').click()
   for _ in range(240):
    f=next((x for x in page.frames if x.name=='twinFrame'),None)
    try:
     if f and await f.evaluate('!!BYTE_NDT.elasticCalibration && BYTE_NDT.elasticOperator.active'):break
    except Exception:pass
    await page.wait_for_timeout(250)
   shell=next(x for x in page.frames if x.name=='shell')
   await shell.locator('#front'+lang).click()
   await page.wait_for_timeout(2000)
   f=next(x for x in page.frames if x.name=='twinFrame')
   await f.wait_for_function('!!window.BYTE_NDT?.manualWorkflow && !!window.BYTE_NDT?.elasticOperator')
   await f.evaluate("samples.length=0;trail.length=0;BYTE_NDT.manualWorkflow.show('scan');draw()")
   await page.wait_for_timeout(800)
   await f.evaluate("BYTE_NDT.manualWorkflow.show('scan')")
   await f.locator('#operatorDesk').scroll_into_view_if_needed()
   # Camera framing only: preserve every operative control and calculated canvas.
   await f.add_style_tag(content='body{margin:0} #operatorDesk{font-size:13px} #manualControls canvas{max-height:430px} ')
   marker=time.monotonic();timings=[]
   for z in [-105,-103,-101,-100,-99,-97]:
    await f.locator('#deskPose_z_mm').fill(str(z))
    await f.locator('#deskPoseApply').click()
    await f.wait_for_function('BYTE_NDT.manualExam.getState().elastic_3d.recordable',timeout=600000)
    await page.wait_for_timeout(700)
    await f.locator('#record').click()
    timings.append({'z_mm':z,'elapsed_s':time.monotonic()-marker})
    await page.wait_for_timeout(600)
   assert await f.evaluate('samples.length')==6
   async with page.expect_download() as dl:
    await f.locator('#download').click()
   await (await dl.value).save_as(str(OUT/lang/f'SCAN_VIDEO_{lang}.json'))
   await f.evaluate("BYTE_NDT.manualWorkflow.show('report')")
   await f.locator('#recordReview').scroll_into_view_if_needed()
   await f.locator('#reviewPoint').select_option('3');await page.wait_for_timeout(1600)
   await f.locator('#archivedRFMode').select_option('rf');await page.wait_for_timeout(1600)
   await f.locator('#reviewPoint').select_option('5');await page.wait_for_timeout(1600)
   video=page.video;await ctx.close();source=await video.path()
   target=OUT/lang/f'EXECUTION_SCAN_{lang}.mp4'
   subprocess.run(['ffmpeg','-y','-loglevel','error','-i',source,'-vf','scale=1280:-2','-c:v','libx264','-preset','fast','-crf','25','-pix_fmt','yuv420p',str(target)],check=True)
   (OUT/lang/'VIDEO_TIMINGS.json').write_text(json.dumps({'scripted_browser_actions':True,'accelerated':False,'sequence':timings},indent=2))
   print('Recorded',lang,target.stat().st_size,flush=True)
  await browser.close()
if __name__=='__main__':asyncio.run(main())
