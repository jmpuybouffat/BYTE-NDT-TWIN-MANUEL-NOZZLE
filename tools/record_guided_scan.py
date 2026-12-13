"""Actual browser recording: part view, guide, mouse motion and saved RF."""
import asyncio,json,os,time,subprocess
from pathlib import Path
from playwright.async_api import async_playwright
OUT=Path('/workspace/exports/BYTE_NDT_GUIDED_SCAN_FR_EN');OUT.mkdir(exist_ok=True)
os.environ['PLAYWRIGHT_BROWSERS_PATH']='/workspace/work/playwright-media'
async def main():
 async with async_playwright() as p:
  b=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for lang in os.environ.get('BYTE_NDT_VIDEO_LANGS','FR,EN').split(','):
   folder=OUT/lang;folder.mkdir(exist_ok=True);ctx=await b.new_context(viewport={'width':1550,'height':1150},record_video_dir=str(OUT/'sources'),record_video_size={'width':1550,'height':1150},accept_downloads=True);t0=time.monotonic();page=await ctx.new_page();marks=[]
   def mark(fr,en):marks.append({'seconds':time.monotonic()-t0,'text':fr if lang=='FR' else en})
   await page.goto('http://127.0.0.1:8511');await page.get_by_role('button',name='Ouvrir le cas soudure — vue et palpage guidé / Open weld case — view and guided scan').click()
   for _ in range(160):
    f=next((x for x in page.frames if x.name=='twinFrame'),None)
    try:
     if f and await f.evaluate('!!BYTE_NDT.scanBandPreparation.selected'):break
    except Exception:pass
    await page.wait_for_timeout(250)
   shell=next(x for x in page.frames if x.name=='shell');await shell.locator('#front'+lang).click();await page.wait_for_timeout(1500);f=next(x for x in page.frames if x.name=='twinFrame')
   await f.evaluate("BYTE_NDT.manualWorkflow.show('prepare')");await f.locator('#scanBandOperational').scroll_into_view_if_needed();await f.locator('#scanBandModel').screenshot(path=str(folder/'VUE_PIECE.png'));await f.locator('#scanBandCut').screenshot(path=str(folder/'VUE_COUPE.png'));mark('Préparer : pièce, soudure, sonde proposée et coupe.','Prepare: part, weld, proposed probe and section.');await page.wait_for_timeout(2500)
   pose=await f.evaluate('C.manual_scan.current_pose');await f.evaluate('(p)=>BYTE_NDT.manualExam.setPose(p)',pose)
   await f.evaluate('BYTE_NDT.scanBandPreparation.refreshViews()');print('GUIDE',lang,await f.locator('#bandGuideReason').inner_text(),flush=True)
   await f.locator('#bandStartGuide').click();mark('Activer le guide. La cible et la pose prévue sont affichées.','Enable guidance. Target and planned pose are displayed.');await f.locator('#bandGoPose').click();await f.wait_for_function('BYTE_NDT.elasticOperator.ready',timeout=600000);await page.wait_for_timeout(1000)
   before=await f.evaluate('BYTE_NDT.manualExam.getRF().pose');n=await f.evaluate('samples.length')
   await f.locator('#dragSensitivity').select_option('0.25');await f.locator('#grabProbe').click()
   await f.locator('#top').scroll_into_view_if_needed();rect=await f.locator('#top').bounding_box();xy=await f.evaluate('surfaceProjection(point(az,z,R+2))');x=rect['x']+xy[0]*rect['width']/720;y=rect['y']+xy[1]*rect['height']/430
   await page.mouse.move(x,y);await page.wait_for_timeout(250);mark('Saisir la sonde, puis déplacer la souris sur la surface.','Pick up the probe, then move the mouse on the surface.');await page.mouse.move(x,y+5,steps=12);await page.wait_for_timeout(700);await f.locator('#grabProbe').click()
   await f.wait_for_function('BYTE_NDT.elasticOperator.ready',timeout=600000);after=await f.evaluate('BYTE_NDT.manualExam.getRF().pose');print('MOUSE',lang,rect,xy,before,after,flush=True);assert after!=before,(before,after);assert await f.evaluate('samples.length')==n
   mark('Nouvelle pose : attendre le RF. Le déplacement seul ne crée pas de point.','New pose: wait for RF. Moving alone does not create a point.');await page.wait_for_timeout(1500);await f.locator('#record').click();assert await f.evaluate('samples.length')==n+1;await f.locator('#operatorDesk').screenshot(path=str(folder/'VUE_PALPAGE.png'));mark('Enregistrer le point : pose, RF et contexte du guide sont conservés.','Record the point: pose, RF and guidance context are saved.');await page.wait_for_timeout(1200)
   await f.locator('#zMinus').click();await f.wait_for_function('BYTE_NDT.elasticOperator.ready',timeout=600000);await f.locator('#record').click();assert await f.evaluate('samples.length')==n+2;mark('Un second déplacement, un nouveau calcul, un nouvel enregistrement.','Another move, a new computation, another recorded point.');await page.wait_for_timeout(1200)
   async with page.expect_download() as dl:await f.locator('#download').click()
   await (await dl.value).save_as(str(folder/f'EXAMEN_GUIDE_{lang}.json'));mark('Exporter le JSON pour reprendre le dossier.','Export JSON to resume the dossier.')
   await f.evaluate("BYTE_NDT.manualWorkflow.show('report')");await f.locator('#recordReview').scroll_into_view_if_needed();await f.locator('#reviewPoint').select_option(str(n+1));await page.wait_for_timeout(1800);mark('Relire chaque point avec ses coordonnées et son RF sauvegardé.','Replay each point with its coordinates and saved RF.');await page.wait_for_timeout(1500)
   video=page.video;await ctx.close();source=await video.path();target=folder/f'PALPAGE_GUIDE_{lang}.mp4';subprocess.run(['ffmpeg','-y','-v','error','-i',source,'-vf','scale=1280:-2','-c:v','libx264','-preset','fast','-crf','24','-pix_fmt','yuv420p',str(target)],check=True)
   probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-of','json',str(target)]));duration=float(probe['format']['duration'])
   def stamp(t):
    ms=int(t*1000);return f'{ms//3600000:02}:{ms%3600000//60000:02}:{ms%60000//1000:02},{ms%1000:03}'
   text=[]
   for i,m in enumerate(marks):
    end=marks[i+1]['seconds'] if i+1<len(marks) else duration
    if end>m['seconds']:text.append(f"{i+1}\n{stamp(m['seconds'])} --> {stamp(end)}\n{m['text']}\n")
   (folder/f'PALPAGE_GUIDE_{lang}.srt').write_text('\n'.join(text));(folder/'VIDEO_CHECKS.json').write_text(json.dumps({'actual_mouse_motion':True,'before_mouse':before,'after_mouse':after,'records':n+2,'duration_s':duration,'accelerated':False,'marks':marks},indent=2));print(lang,'recorded',duration,'s',before,after,flush=True)
  await b.close()
if __name__=='__main__':asyncio.run(main())
