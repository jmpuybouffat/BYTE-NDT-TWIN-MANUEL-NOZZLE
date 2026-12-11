"""Real browser check of probe movement -> worker RF -> saved point -> FR/EN."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
from front_ui import operator_front

with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=b.new_page(viewport={'width':1500,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 root=Path('assets')
 page.set_content(operator_front((root/'OUVRIR_TWIN_MANUEL_FR.html').read_text(),(root/'MANUEL_TWIN_MANUEL_FR_EN.html').read_text()))
 outer=page.main_frame;twin=page.frames[1]
 twin.wait_for_function('!!window.BYTE_NDT?.manualExam',timeout=90000)
 twin.locator('#stepButton_scan').click()
 twin.wait_for_function('!scatteringState().pending && !scatteringState().preview',timeout=90000)
 initial=twin.evaluate('({error:scatteringState().error,model:scatteringState().model,events:scatteringState().events.map(e=>({t:e.t,amp:e.amp,wave:!!e.waveform})),pose:scatteringState().pose})')
 print('Initial',json.dumps(initial));assert not initial.get('error');assert initial['events'][0]['wave']
 # Exercise rapid queued changes; final response must match final probe position.
 twin.evaluate('''() => {z=-103;draw();z=-106;draw();z=-107;draw();}''')
 assert twin.locator('#record').is_disabled()
 assert twin.evaluate('scatteringState().pending || scatteringState().pose.z_mm===-107')
 twin.wait_for_function('!scatteringState().pending && !scatteringState().preview && scatteringState().pose?.z_mm===-107',timeout=90000)
 final=twin.evaluate('scatteringState().events[0].t');assert abs(final-initial['events'][0]['t'])>.1
 twin.locator('#record').click()
 assert twin.evaluate('samples.at(-1).echo_events[0].waveform.rf.length')>100
 saved=twin.evaluate('JSON.stringify(samples)')
 twin.locator('#stepButton_report').click()
 with page.expect_download() as download:
  twin.locator('#exportDetailedManualReport').click()
 report=download.value;report.save_as('/tmp/CONNECTED_BROADBAND_REPORT.html')
 assert 'BYTE_NDT_BROADBAND_DIRECT_V1' in Path('/tmp/CONNECTED_BROADBAND_REPORT.html').read_text()
 outer.locator('#frontEN').click()
 twin=page.frames[1];twin.wait_for_function('C.language==="EN" && !!window.BYTE_NDT?.manualExam',timeout=90000)
 assert twin.evaluate('JSON.stringify(samples)')==saved
 twin.locator('#stepButton_scan').click();twin.wait_for_function('!scatteringState().pending && !scatteringState().preview',timeout=90000)
 assert twin.evaluate('C.acoustic_signal.mode')=='BROADBAND_DIRECT'
 assert not errors,errors
 print('PASS: live probe movement changes computed RF, stale signal cleared, pending record blocked, RF archived and exported, FR/EN retention')
 b.close()
