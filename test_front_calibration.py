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
 # Reuse acoustic SDH references as a JSON export from the previous revision would.
 p.evaluate('''() => {
  const scene=blockInput(),instrument={gain_db:20,window_start_us:0,window_end_us:100,gate_start_us:0,gate_end_us:95,threshold_percent:1};
  for(const [id,x] of [['H1',25],['H2',50],['H3',75]]){
   const result=computeBlockAcoustic(ScalarScattering,{...scene,x_mm:x,field:false});const e=result.events.find(q=>q.id===id);
   virtualV1.readings.push({...e,instrument:VirtualInstrument.evaluate(e,instrument),created_utc:new Date().toISOString()});
  }C.virtual_calibration_readings=livingClone(virtualV1.readings);
 }''')
 p.locator('#stepButton_dac').click()
 p.locator('#buildCapturedSDHCurve').click()
 assert p.evaluate('C.calibration_session?.distance_status')=='VIRTUAL_V1_CHECKS_RECORDED',p.locator('#capturedCurveStatus').inner_text()
 assert p.evaluate('C.calibration_session.v1.virtual_verification.id')==p.evaluate('v1Bench.verification.id')
 p.locator('#stepButton_transfer').click()
 for id,value in [('transferBlockSteel','Reference steel'),('transferNozzleSteel','Nozzle steel'),('transferMethod','Training zero transfer; no physical material qualification'),('materialTransferDB','0')]:p.locator('#'+id).fill(value)
 p.locator('#saveMaterialTransfer').click();p.locator('#activateManualCalibration').click();assert p.evaluate('C.calibration_session.apply_to_synthetic_scan'),p.locator('#manualCalibrationLinkStatus').inner_text()
 p.locator('#stepButton_scan').click()
 p.wait_for_function('!scatteringState().pending && !scatteringState().preview',timeout=90000)
 assert p.evaluate('currentScanCorrection().events.every(e=>e.status==="BROADBAND_REFERENCE_REQUIRED")')
 p.locator('#acousticSignalMode').select_option('LEGACY_MONOCHROMATIC')
 p.wait_for_function('!scatteringState().pending',timeout=60000);r=p.evaluate('currentScanCorrection().events.find(e=>e.status==="CORRECTED_NUMERICALLY")');assert r
 originalAnalysis=p.evaluate('JSON.stringify(currentScanCorrection())');p.evaluate('BYTE_NDT.manualExam.setDisplayRange(800)');assert p.evaluate('JSON.stringify(currentScanCorrection())')==originalAnalysis
 assert abs(r['instrument_time_us']-r['time_us']-2)<1e-9
 assert abs(r['distance_readout_mm']-r['sound_path_mm'])<1e-7
 p.locator('#stepButton_scan').click()
 p.locator('#record').click();saved=p.evaluate('JSON.stringify(samples.at(-1))')
 p.locator('#stepButton_report').click()
 before=p.evaluate('JSON.stringify(C.calibration_session)');points=p.evaluate('JSON.stringify(samples)');page.locator('#frontEN').click();p=page.frames[1];p.wait_for_function('C.language==="EN" && !!window.BYTE_NDT?.uiHandoff',timeout=90000)
 assert p.evaluate('JSON.stringify(C.calibration_session)')==before
 assert p.evaluate('JSON.stringify(samples)')==points
 p.wait_for_function('!scatteringState().pending',timeout=90000)
 assert p.evaluate('currentScanCorrection().events.some(e=>e.status==="CORRECTED_NUMERICALLY")')
 assert not errors,errors
 print('PASS language switch retains completed V1, CAD, signed transfer, activated profile and immutable recorded point')
 b.close()
