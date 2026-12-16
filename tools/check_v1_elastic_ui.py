"""Browser checks with a real, inexpensive elastic response fixture.

No network service or physical model surrogate. Checks request identity,
physical-result rendering, archived-data separation and JSON persistence.
"""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
from front_ui import operator_front
from v1_physics.engine import calculate
cfg=dict(active=True,v1_elastic=True,steel_density=7850,steel_longitudinal=5920,wedge_density=1050,wedge_longitudinal=2362.2,wedge_shear=1100,wedge_source_height=8,inner_wall_reflection=False,wall_reflection_count=1,source_aperture='POINT',aperture_width_mm=6,aperture_height_mm=6,aperture_order=5)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1500,'height':1100});errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content(operator_front(Path('assets/OUVRIR_TWIN_MANUEL_FR.html').read_text(),Path('assets/MANUEL_TWIN_MANUEL_FR_EN.html').read_text()))
    frame=page.frames[1];frame.wait_for_function('!!window.BYTE_NDT?.elasticV1')
    page.evaluate("""c=>{window.requests=[];window.addEventListener('message',e=>{if(e.data?.type==='BYTE_NDT_ELASTIC_REQUEST')window.requests.push(e.data.request)});window.postMessage({type:'BYTE_NDT_ELASTIC_SERVER',configuration:c},'*')}""",cfg)
    frame.evaluate("BYTE_NDT.manualWorkflow.show('v1')")
    frame.locator('#ev1Compute').wait_for(state='visible')
    assert frame.locator('#v1Workbench').is_hidden()
    assert page.evaluate('requests.length')==0
    before=frame.evaluate('JSON.stringify({samples,profile:C.elastic_calibration_session||null})')
    frame.locator('#ev1Compute').click();page.wait_for_function('requests.length>0')
    req=page.evaluate('requests[0]');assert req['input']['purpose']=='elastic_v1'
    # Browser test uses an actual computed response but economical quadrature.
    data={**req['input'],'aperture_order':3,'angular_order':64,'axial_order':12,'field':True}
    q=calculate(data,cfg);q['input']=req['input']
    response=dict(request_id=req['request_id'],fingerprint=req['fingerprint'],v1_rf=q)
    page.evaluate("""x=>window.postMessage({type:'BYTE_NDT_ELASTIC_SERVER',configuration:x.c,response:x.r},'*')""",dict(c=cfg,r=response))
    frame.wait_for_function('!BYTE_NDT.elasticV1.getState().pending')
    assert frame.locator('#ev1Record').is_enabled()
    assert 'TT :' in frame.locator('#ev1Summary').inner_text()
    frame.locator('#ev1Contribution').select_option('PT');frame.locator('#ev1Scale').select_option('20')
    frame.locator('#ev1Record').click()
    assert frame.evaluate('C.elastic_v1_readings.length')==1
    assert frame.evaluate('JSON.stringify({samples,profile:C.elastic_calibration_session||null})')==before
    assert frame.evaluate('BYTE_NDT.manualExam.snapshot().elastic_v1_readings.length')==1
    frame.locator('#ev1Front').fill('207.5');frame.locator('#ev1Front').dispatch_event('change')
    assert frame.locator('#ev1Record').is_disabled()
    # Language changes preserve the raw elastic capture and the examination.
    saved=frame.evaluate('JSON.stringify(C.elastic_v1_readings)')
    page.locator('#frontEN').click();frame=page.frames[1]
    frame.wait_for_function('C.language==="EN" && !!window.BYTE_NDT?.elasticV1')
    assert frame.evaluate('JSON.stringify(C.elastic_v1_readings)')==saved
    snapshot=frame.evaluate('BYTE_NDT.manualExam.snapshot()')
    page.locator('#frontLoadFile').set_input_files({'name':'V1_TEST.json','mimeType':'application/json','buffer':json.dumps(snapshot).encode()})
    page.wait_for_timeout(500)
    frame=page.frames[1];frame.wait_for_function('!!window.BYTE_NDT?.elasticV1 && C.elastic_v1_readings?.length===1')
    assert frame.evaluate('JSON.stringify(C.elastic_v1_readings)')==saved
    assert not errors,errors
    browser.close()
print('PASS elastic V1 UI, explicit request, real RF rendering, capture, stale-pose guard, snapshot, FR/EN retention, scan/profile untouched')
