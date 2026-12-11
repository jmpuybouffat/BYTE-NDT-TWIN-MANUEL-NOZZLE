import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from front_ui import operator_front
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);p=b.new_page(viewport={'width':1400,'height':1000});errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.set_content(operator_front(Path('assets/OUVRIR_TWIN_MANUEL_FR.html').read_text(),Path('assets/MANUEL_TWIN_MANUEL_FR_EN.html').read_text()));page=p;p=p.frames[1];p.wait_for_function("typeof window.BYTE_NDT?.v1Calibration?.setPose==='function'",timeout=60000)
 p.locator('#stepButton_v1').click()
 for stage,front in [('R100',208),('SDH',112),('ANGLE',97)]:
  p.evaluate('(q)=>BYTE_NDT.v1Calibration.setPose(q)',{'stage':stage,'front_mm':front});p.wait_for_function('!v1Bench.pending&&!!v1Bench.result',timeout=90000);p.locator('#v1BenchCapture').click()
  if stage=='SDH':p.locator('#v1AdoptDistance').click()
 p.locator('#v1BenchComplete').click();assert p.evaluate('!!v1Bench.verification'),p.locator('#v1BenchMessage').inner_text()
 # Acquire three references with the same broadband kernel, without reusing harmonic amplitudes.
 p.evaluate("() => {clearTimeout(blockWorkbench.timer);blockWorkbench.worker?.terminate();blockWorkbench.worker=null;blockWorkbench.instrument.gain_db=10;}")
 for id,x in [('H1',25),('H2',50),('H3',75)]:
  p.evaluate('(q)=>{blockWorkbench.selected=q.id;blockWorkbench.x=q.x}',{'id':id,'x':x})
  reading=p.evaluate('async()=>await BYTE_NDT.manualExam.captureBroadbandSDH()')
  assert reading['waveform']['schema']=='BYTE_NDT_BROADBAND_DIRECT_V1'
  print('Broadband SDH',id,reading['instrument']['screen_percent'],flush=True)
 p.locator('#stepButton_dac').click();p.locator('#buildCapturedSDHCurve').click()
 assert p.evaluate('!!C.calibration_session?.broadband_reference'),p.locator('#capturedCurveStatus').inner_text()
 p.locator('#stepButton_transfer').click()
 for id,value in [('transferBlockSteel','Reference steel'),('transferNozzleSteel','Nozzle steel'),('transferMethod','Declared numerical zero transfer for like material; not experimental validation'),('materialTransferDB','0')]:p.locator('#'+id).fill(value)
 p.locator('#saveMaterialTransfer').click();p.locator('#activateManualCalibration').click()
 p.locator('#stepButton_scan').click();p.wait_for_function('!scatteringState().pending && !scatteringState().preview',timeout=90000)
 correction=p.evaluate('currentScanCorrection()')
 assert correction['events'][0]['status']=='CORRECTED_NUMERICALLY',correction
 assert p.locator('#acousticSignalMode').is_visible()
 p.locator('#record').click();point=p.evaluate('samples.at(-1)')
 assert point['echo_events'][0]['waveform']['rf']
 assert point['calibration_analysis']['events'][0]['status']=='CORRECTED_NUMERICALLY'
 assert not errors,errors
 print('PASS broadband SDH capture -> matching DAC/TCG -> signed transfer -> live broadband correction -> immutable point')
 b.close()
