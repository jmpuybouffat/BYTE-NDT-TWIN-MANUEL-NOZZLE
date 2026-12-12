"""Record actual browser RF updates in a presentation-only layout."""
from pathlib import Path
import time
import sys
import os
os.environ["PLAYWRIGHT_BROWSERS_PATH"]="/workspace/work/playwright-media"
from playwright.sync_api import sync_playwright
LANG=sys.argv[1] if len(sys.argv)>1 else 'FR'
OUT=Path('/workspace/exports/BYTE_NDT_TWIN_PACKAGE_FR_EN_2026-12-12')/LANG;RAW=OUT/'sources_video';RAW.mkdir(exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 context=b.new_context(viewport={'width':1280,'height':720},record_video_dir=str(RAW),record_video_size={'width':1280,'height':720})
 page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_content((OUT/'OUVRIR_DEMO_HORS_LIGNE.html').read_text())
 page.wait_for_function('!!window.BYTE_NDT?.manualExam',timeout=90000)
 page.locator('#stepButton_scan').click();page.wait_for_function('!scatteringState().pending&&!scatteringState().preview',timeout=90000)
 page.evaluate('''() => {
 document.body.classList.remove('workflowActive','deskOpen');
 const monitor=document.createElement('main');monitor.id='captureMonitor';
 monitor.innerHTML='<header><b>BYTE NDT · Palpage — calcul en direct</b><span>Cas synthétique · A-scan direct scalaire</span></header><div id="captureGrid"><section id="captureSurface"><h2>Déplacer la sonde</h2></section><section id="captureRF"><h2>Observer le RF et son enveloppe</h2></section></div><footer id="capturePosition"></footer>';
 document.body.append(monitor);document.getElementById('captureSurface').append(document.getElementById('top'));
 document.getElementById('captureRF').append(document.getElementById('broadbandLivePanel'));
 const style=document.createElement('style');style.textContent='body{margin:0!important;background:#f3f6f7!important}body>:not(#captureMonitor):not(script):not(style){display:none!important}#captureMonitor{font:18px Arial;color:#15323d}#captureMonitor header{height:74px;padding:15px 25px;box-sizing:border-box;background:#092530;color:white;display:flex;flex-direction:column;gap:8px}#captureMonitor header span{font-size:15px;color:#8ce0d4}#captureGrid{display:grid;grid-template-columns:48% 52%;height:578px;overflow:hidden;padding:0 12px;gap:12px}#captureGrid section{min-width:0}#captureGrid h2{font-size:21px;margin:12px 0}#captureSurface canvas{width:100%!important;height:492px!important;object-fit:contain;object-position:top}#captureRF .card{padding:10px;background:white}#captureRF canvas{width:100%!important;height:280px!important}#captureRF label,#captureRF .small{font-size:14px}#captureMonitor footer{font-weight:bold;font-size:23px;background:#dff3ef;padding:15px 25px}';document.head.append(style);
 }''')
 assert page.locator('#captureMonitor').is_visible()
 if LANG=='EN':
  page.evaluate('''() => {document.querySelector('#captureMonitor header b').textContent='BYTE NDT · Manual scanning — live calculation';document.querySelector('#captureMonitor header span').textContent='Preparation edition · synthetic case · direct scalar A-scan';document.querySelector('#captureSurface h2').textContent='Move the probe';document.querySelector('#captureRF h2').textContent='Observe the RF and envelope';}''')
 clip_start=page.evaluate('performance.now()/1000')
 wall_start=time.monotonic()
 for z in [-106,-104,-102,-100,-98,-96,-94,-96,-98,-100]:
  caption=f'Az −50° · Z {z} mm · '+('orientation 0° · RF direct scalaire' if LANG=='FR' else 'heading 0° · direct scalar RF')
  page.evaluate('(s)=>document.getElementById("capturePosition").textContent=s',caption)
  page.evaluate('(v)=>BYTE_NDT.manualExam.setPose({azimuth_deg:-50,z_mm:v,heading_deg:0})',z)
  page.wait_for_timeout(650)
 duration=time.monotonic()-wall_start
 assert not errors,errors
 # Save the visible demonstration and cut away initial load/calculation in ffmpeg.
 video=page.video;page.screenshot(path=str(OUT/'visuels/10_monitor_video.png'))
 page.close();context.close();path=Path(video.path());
 import json
 (RAW/'capture_timing.json').write_text(json.dumps({'raw_file':path.name,'start_s':clip_start,'duration_s':duration,'model':'DIRECT_SCALAR_KIRCHHOFF_BROADBAND','no_private_data':True,'layout':'Presentation layout; actual probe API and computed RF'},indent=2))
 b.close();print('Recorded actual RF movement',path,duration,flush=True)
