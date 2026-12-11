from pathlib import Path
import time,json
from playwright.sync_api import sync_playwright
from front_ui import operator_front

with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1500,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 root=Path('assets');page.set_content(operator_front((root/'OUVRIR_TWIN_MANUEL_FR.html').read_text(),(root/'MANUEL_TWIN_MANUEL_FR_EN.html').read_text()))
 f=page.frames[1];f.wait_for_function('!!window.BYTE_NDT?.manualExam',timeout=90000);f.wait_for_function('!scatteringState().pending && !scatteringState().preview',timeout=90000)
 measurements=[]
 for z in (-101,-102,-103):
  begin=time.perf_counter();result=f.evaluate('(v)=>BYTE_NDT.manualExam.streamPose({azimuth_deg:-50,z_mm:v,heading_deg:0})',z);assert result['accepted']
  f.wait_for_function('(v)=>!scatteringState().pending && scatteringState().pose?.z_mm===v',arg=z,timeout=90000)
  preview=(time.perf_counter()-begin)*1000
  if f.evaluate('!!scatteringState().preview'):assert f.locator('#record').is_disabled()
  f.wait_for_function('(v)=>!scatteringState().pending && !scatteringState().preview && scatteringState().pose?.z_mm===v',arg=z,timeout=90000)
  full=(time.perf_counter()-begin)*1000
  assert not f.locator('#record').is_disabled()
  measurements.append(dict(z_mm=z,first_response_ms=round(preview,1),refined_response_ms=round(full,1)))
 # Compare a true indication variation and restore, at fixed pose and solver.
 f.locator('#stepButton_flaws').click();f.locator('#instructor').check();f.locator('#livingFreeze').click()
 ref=f.evaluate('livingEdit.reference.events[0].amp');assert ref>0
 f.locator('#living_depth_mm').fill('11');f.locator('#livingApply').click()
 f.wait_for_function('!scatteringState().pending && !scatteringState().preview',timeout=90000)
 variant=f.evaluate('scatteringState().events[0].amp');assert abs(variant-ref)>1e-6
 f.locator('#livingRestore').click();f.wait_for_function('!scatteringState().pending && !scatteringState().preview',timeout=90000)
 assert abs(f.evaluate('scatteringState().events[0].amp')-ref)<1e-12
 assert not errors,errors
 print(json.dumps(measurements));Path('/tmp/NOZZLE_MOTION_TIMING.json').write_text(json.dumps(measurements,indent=2))
 print('PASS: nonblocking streamed poses, preview cannot record, refined recording ready, indication variation and exact restore')
 b.close()
