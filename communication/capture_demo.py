"""Capture a synthetic public training case; never reads private attachments."""
from pathlib import Path
import json,re,sys
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from front_ui import operator_front
LANG=sys.argv[1] if len(sys.argv)>1 else 'FR'
OUT=Path('/workspace/exports/BYTE_NDT_TWIN_PACKAGE_FR_EN_2026-12-12')/LANG;ART=OUT/'visuels';ART.mkdir(parents=True,exist_ok=True)

def main():
 with sync_playwright() as w:
  browser=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  page=browser.new_page(viewport={'width':1600,'height':1000},device_scale_factor=1)
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.set_content(operator_front((ROOT/f'assets/OUVRIR_TWIN_MANUEL_{LANG}.html').read_text(),(ROOT/'assets/MANUEL_TWIN_MANUEL_FR_EN.html').read_text()))
  twin=page.frames[1];twin.wait_for_function('!!window.BYTE_NDT?.manualExam',timeout=90000)
  page.screenshot(path=str(ART/'01_cas.png'))
  twin.locator('#stepButton_v1').click()
  for stage,front in [('R100',208),('SDH',112),('ANGLE',97)]:
   twin.evaluate('(q)=>BYTE_NDT.v1Calibration.setPose(q)',{'stage':stage,'front_mm':front})
   twin.wait_for_function('!v1Bench.pending&&!!v1Bench.result',timeout=90000);twin.locator('#v1BenchCapture').click()
   if stage=='SDH':twin.locator('#v1AdoptDistance').click()
  twin.locator('#v1BenchComplete').click();assert twin.evaluate('!!v1Bench.verification')
  page.screenshot(path=str(ART/'02_v1.png'))
  twin.evaluate("() => {clearTimeout(blockWorkbench.timer);blockWorkbench.worker?.terminate();blockWorkbench.worker=null;blockWorkbench.instrument.gain_db=10;}")
  for target,x in [('H1',25),('H2',50),('H3',75)]:
   twin.evaluate('(q)=>{blockWorkbench.selected=q.id;blockWorkbench.x=q.x}',{'id':target,'x':x})
   reading=twin.evaluate('async()=>await BYTE_NDT.manualExam.captureBroadbandSDH()')
   assert reading['waveform']['schema']=='BYTE_NDT_BROADBAND_DIRECT_V1'
  twin.locator('#stepButton_dac').click();twin.locator('#buildCapturedSDHCurve').click()
  assert twin.evaluate('!!C.calibration_session?.broadband_reference')
  page.screenshot(path=str(ART/'03_cad.png'))
  twin.locator('#stepButton_transfer').click()
  for selector,value in [('transferBlockSteel','Acier de référence — hypothèse de démonstration'),('transferNozzleSteel','Acier du cas synthétique'),('transferMethod','Exercice numérique : transfert nul déclaré, non mesuré sur pièce réelle'),('materialTransferDB','0')]:twin.locator('#'+selector).fill(value)
  twin.locator('#saveMaterialTransfer').click();twin.locator('#activateManualCalibration').click()
  twin.locator('#stepButton_scan').click();twin.wait_for_function('!scatteringState().pending && !scatteringState().preview',timeout=90000)
  for position in [-105,-103,-101,-100,-98,-95]:
   result=twin.evaluate('async(z)=>await BYTE_NDT.manualExam.setPose({azimuth_deg:-50,z_mm:z,heading_deg:0})',position)
   assert result['accepted']
   twin.locator('#record').click()
   if position==-100:
    page.screenshot(path=str(ART/'04_palpage.png'))
    twin.locator('#broadbandLivePanel').screenshot(path=str(ART/'05_rf.png'))
  assert twin.evaluate('samples.length')==6
  twin.locator('#stepButton_report').click()
  for selector,value in [('reportOperator','BYTE NDT — démonstration synthétique'),('reportProcedure','DEMO_FORMATION_R01'),('reportNotes','Cas synthétique de formation. Six poses à Az −50°, orientation 0°, MWB équivalente 45° / 4 MHz. Signal direct scalaire large bande. V1, CAD/TCG et transfert : exercices numériques ; transfert zéro déclaré, non mesuré. Aucune qualification industrielle. Réflexions et conversions L/T non incluses dans cet A-scan opérateur.')]:twin.locator('#'+selector).fill(value)
  twin.locator('#archivedRFMode').select_option('rf');page.screenshot(path=str(ART/'06_relecture.png'))
  twin.locator('#reviewAscan').screenshot(path=str(ART/'07_rf_archive.png'))
  snapshot=twin.evaluate('nozzleSnapshot()')
  snapshot['package_provenance']={'case':'SYNTHETIC_PUBLIC_TRAINING_DEMO','date':'2026-12-12','operator_model':'DIRECT_SCALAR_KIRCHHOFF_BROADBAND','not_experimental_data':True,'numerical_calibration_exercise':True}
  if LANG=='EN':
   snapshot['manual_scan']['exercise_report']={'operator':'BYTE NDT — synthetic demonstration','procedure':'DEMO_TRAINING_R01','observations':'Synthetic training case. Six probe poses. Direct scalar broadband RF; numerical V1/DAC/TCG and declared zero transfer, not physical instrument calibration. Reflected/converted nozzle paths are not included.'}
  (OUT/'CAS_DEMO_6_POINTS.json').write_text(json.dumps(snapshot,ensure_ascii=False,allow_nan=False))
  with page.expect_download() as downloaded:twin.locator('#exportDetailedManualReport').click()
  downloaded.value.save_as(OUT/'RAPPORT_EXEMPLE_DEMO.html')
  twin.locator('#compareRecordedMaximum').click()
  twin.wait_for_function('!!livingEdit.reference && !scatteringState().pending && !scatteringState().preview',timeout=90000)
  baseline=twin.evaluate('({pose:livingEdit.reference.inputs.pose,peak:Math.max(...livingEdit.reference.events.map(e=>e.amp))})')
  twin.locator('#living_length_mm').fill('8');twin.locator('#livingApply').click()
  twin.wait_for_function('!scatteringState().pending&&!scatteringState().preview&&!livingEdit.waiting',timeout=90000)
  twin.locator('#variationRFMode').select_option('rf')
  twin.locator('#variationRFComparison').screenshot(path=str(ART/'08_variation_rf.png'))
  twin.locator('#livingControls').screenshot(path=str(ART/'09_variation.png'))
  comparison={'reference':baseline,'variant_peak':twin.evaluate('Math.max(...scatteringState().events.map(e=>e.amp))'),'change':{'length_mm':[6,8]},'scope':'Synthetic direct scalar operator response; not an elastic/GTD result'}
  import math
  comparison['peak_change_db']=20*math.log10(comparison['variant_peak']/baseline['peak'])
  (OUT/'MESURES_DEMO.json').write_text(json.dumps(comparison,indent=2,ensure_ascii=False,allow_nan=False))
  twin.locator('#livingRestore').click();twin.wait_for_function('!scatteringState().pending&&!scatteringState().preview&&!livingEdit.waiting',timeout=90000)
  html=(ROOT/f'assets/OUVRIR_TWIN_MANUEL_{LANG}.html').read_text();snapshot['manual_resume']=True
  encoded=json.dumps(snapshot,ensure_ascii=True,allow_nan=False).replace('<','\\u003c')
  html=re.sub(r'/\*CONFIG_START\*/.*?/\*CONFIG_END\*/',lambda _:'/*CONFIG_START*/'+encoded+'/*CONFIG_END*/',html,count=1,flags=re.S)
  (OUT/'OUVRIR_DEMO_HORS_LIGNE.html').write_text(html)
  # Verify the distributed standalone, not just the source page.
  check=browser.new_page();check.set_content(html)
  check.wait_for_function('!!window.BYTE_NDT?.manualExam && samples.length===6',timeout=90000)
  assert check.evaluate('samples.every(s=>s.echo_events?.some(e=>e.waveform?.rf?.length>100))')
  check.locator('#stepButton_report').click();check.locator('#archivedRFMode').select_option('rf')
  assert '6' in check.locator('#workflowSummary').inner_text() if check.locator('#workflowSummary').count() else True
  assert not errors,errors
  wrapper=operator_front(html,(ROOT/'assets/MANUEL_TWIN_MANUEL_FR_EN.html').read_text(),(ROOT/'assets/FICHES_ACOUSTIQUE_FR_EN.html').read_text())
  wrapper+='<script>document.getElementById("frontHelp").click();</script>'
  (OUT/'START_TWIN_WITH_GUIDE.html').write_text(wrapper)
  browser.close()
  (OUT/'CONTROLE_CAPTURES.json').write_text(json.dumps({'six_points_reopened':True,'six_rf_arrays_present':True,'browser_errors':errors,'case_source':'public default synthetic case','calibration':'numerical V1/DAC/declared transfer only'},indent=2))
  print('PASS: synthetic V1/DAC/transfer, six RF points, standalone reopening, report, variation; no private data',flush=True)

if __name__=='__main__':main()
