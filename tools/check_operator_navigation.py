"""Opening Scan must not launch an unrequested RF; a real move must."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from front_ui import operator_front
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(operator_front(Path('assets/OUVRIR_TWIN_MANUEL_FR.html').read_text(),Path('assets/MANUEL_TWIN_MANUEL_FR_EN.html').read_text()))
 f=page.frames[1];f.wait_for_function('!!window.BYTE_NDT?.uiHandoff')
 configuration={'active':True,'steel_density':7850,'steel_longitudinal':5920,'wedge_density':1050,'wedge_longitudinal':2362.2,'wedge_shear':1100,'wedge_source_height':8,'inner_wall_reflection':False,'wall_reflection_count':1,'source_aperture':'POINT','aperture_width_mm':6,'aperture_height_mm':6,'aperture_order':5}
 page.evaluate("""c=>{window.requests=[];window.addEventListener('message',e=>{if(e.data?.type==='BYTE_NDT_ELASTIC_REQUEST')window.requests.push(e.data.request)});window.postMessage({type:'BYTE_NDT_ELASTIC_SERVER',configuration:c},'*')}""",configuration)
 f.wait_for_function('BYTE_NDT.elasticOperator.active');f.evaluate("BYTE_NDT.manualWorkflow.show('scan')");page.wait_for_timeout(800);assert page.evaluate('requests.length')==0
 f.evaluate("BYTE_NDT.manualWorkflow.show('report');BYTE_NDT.manualWorkflow.show('scan')");page.wait_for_timeout(800);assert page.evaluate('requests.length')==0
 before=f.evaluate('JSON.stringify(samples)');f.evaluate('manualNudge(0,1)');page.wait_for_timeout(800);assert page.evaluate('new Set(requests.map(r=>r.request_id)).size')==1;assert f.evaluate('JSON.stringify(samples)')==before;assert not errors,errors
 print('PASS initial/open/reopen Scan: no RF request; actual 0.5 mm move: one RF request; records unchanged');b.close()
