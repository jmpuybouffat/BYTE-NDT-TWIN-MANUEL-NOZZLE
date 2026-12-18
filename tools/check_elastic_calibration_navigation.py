"""Elastic DAC step excludes scalar diagrams and retains its real block editor."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from front_ui import operator_front
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1500,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(operator_front(Path('assets/OUVRIR_TWIN_MANUEL_FR.html').read_text(),Path('assets/MANUEL_TWIN_MANUEL_FR_EN.html').read_text()))
 f=page.frames[1];f.wait_for_function('!!window.BYTE_NDT?.elasticCalibration')
 cfg=dict(active=True,v1_elastic=True,steel_density=7850,steel_longitudinal=5920,wedge_density=1050,wedge_longitudinal=2362.2,wedge_shear=1100,wedge_source_height=8,inner_wall_reflection=False,wall_reflection_count=1,source_aperture='POINT',aperture_width_mm=6,aperture_height_mm=6,aperture_order=5)
 page.evaluate("c=>{window.requests=[];window.addEventListener('message',e=>{if(e.data?.type==='BYTE_NDT_ELASTIC_REQUEST')window.requests.push(e.data.request)});window.postMessage({type:'BYTE_NDT_ELASTIC_SERVER',configuration:{...c,active:false,v1_elastic:false}},'*')}",cfg)
 f.locator('#stepButton_dac').click();f.locator('#elasticEnableCalibration').click();page.wait_for_function('requests.length>=1')
 activation=page.evaluate('requests[0]');assert activation['input']['purpose']=='enable_elastic_v1'
 page.evaluate("x=>window.postMessage({type:'BYTE_NDT_ELASTIC_SERVER',configuration:x.c,response:{request_id:x.a.request_id,fingerprint:x.a.fingerprint,v1_enabled:true}},'*')",dict(c=cfg,a=activation))
 f.wait_for_function('!!BYTE_NDT.elasticOperator.active');assert f.locator('#step_dac').is_visible();page.evaluate('requests=[]')
 f.locator('#stepButton_dac').click()
 assert f.locator('#elasticCalibrationPanel').is_visible()
 assert f.locator('#sdhBlockWorkbench').is_hidden()
 assert f.locator('#calibrationPanel').is_hidden()
 assert f.evaluate('document.getElementById("blockDim_thickness_mm").closest("section").id')=='elasticCalibrationPanel'
 f.locator('#elasticCalibrationPanel details summary').click();f.locator('#blockDim_thickness_mm').fill('65');f.locator('#blockDim_thickness_mm').dispatch_event('change')
 assert f.evaluate('blockWorkbench.thickness_mm')==65
 assert '65 mm' in f.locator('#elasticBlockSummary').inner_text()
 assert page.evaluate('requests.length')==0
 # Only explicit compute sends the declared geometry to the elastic server.
 f.evaluate('blockWorkbench.reflections=3;blockWorkbench.angle=70')
 f.locator('#elasticComputeReferences').click();page.wait_for_function('requests.length>0')
 request=page.evaluate('requests[0]');assert request['input']['purpose']=='elastic_sdh_calibration'
 assert request['input']['block']['thickness_mm']==65
 assert request['input']['block']['reflections_before_target']==0
 assert request['input']['block']['angle_deg']==f.evaluate('C.mwb.refracted_angle_deg')
 # Turn mode off: original diagram and editor restored, numerical data untouched.
 before=f.evaluate('JSON.stringify({samples,probe:C.mwb,geometry:C.geometry})')
 page.evaluate("c=>window.postMessage({type:'BYTE_NDT_ELASTIC_SERVER',configuration:{...c,active:false}},'*')",cfg)
 f.wait_for_function('!BYTE_NDT.elasticOperator.active');assert f.locator('#sdhBlockWorkbench').is_visible()
 assert f.evaluate('document.getElementById("blockDim_thickness_mm").closest("section").id')=='sdhBlockWorkbench'
 assert f.evaluate('blockWorkbench.thickness_mm')==65
 assert f.evaluate('JSON.stringify({samples,probe:C.mwb,geometry:C.geometry})')==before
 assert not errors,errors
 b.close()
print('PASS elastic DAC navigation, scalar diagrams hidden, block editor retained, explicit physical request, reversible mode, dossier preserved')
