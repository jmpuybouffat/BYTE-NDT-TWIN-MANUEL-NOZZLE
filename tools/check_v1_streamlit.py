"""Real Streamlit -> component FIFO -> Python V1 -> browser smoke check."""
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1500,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:8520');page.get_by_text('Moteur 3D avec sabot — validation / 3D wedge engine — validation',exact=True).click()
    page.get_by_label('Activer le RF 3D avec sabot / Enable wedge-coupled 3D RF',exact=True).focus();page.keyboard.press('Space')
    page.wait_for_function("!document.querySelector('input[aria-label=\"V1 : RF élastique avec sabot — recherche / V1: elastic wedge RF — research\"]').disabled")
    page.get_by_label('V1 : RF élastique avec sabot — recherche / V1: elastic wedge RF — research',exact=True).focus();page.keyboard.press('Space')
    target=None
    for _ in range(60):
        for f in page.frames:
            try:
                if f.evaluate('!!window.BYTE_NDT?.elasticV1'):target=f;break
            except Exception:pass
        if target:break
        page.wait_for_timeout(500)
    assert target,'V1 frontend missing'
    target.wait_for_function('C.elastic_3d_configuration?.v1_elastic===true',timeout=30000)
    target.evaluate("BYTE_NDT.manualWorkflow.show('v1')")
    target.locator('#ev1Compute').wait_for(state='visible')
    # Economical real numerical solve for routing, no fabricated response.
    target.evaluate("""()=>{window.addEventListener('message',e=>{if(e.data?.type==='BYTE_NDT_ELASTIC_SERVER')window.ev1Reply=e.data});const input={purpose:'elastic_v1',stage:'R100',front_mm:208,nominal_angle_deg:45,frequency_MHz:4,velocity_m_s:3240,index_mm:8,aperture_order:3,angular_order:64,axial_order:12,frequency_count:257,field:true};const configuration=C.elastic_3d_configuration;window.parent.postMessage({type:'BYTE_NDT_ELASTIC_REQUEST',request:{request_id:'V1_BACKEND_SMOKE',input,fingerprint:JSON.stringify({input,configuration})}},'*')}""")
    target.wait_for_function("window.ev1Reply?.response?.request_id==='V1_BACKEND_SMOKE'",timeout=90000)
    response=target.evaluate('ev1Reply.response');assert not response.get('error'),response
    assert response['v1_rf']['model']=='V1_ELASTIC_WEDGE_RAY_KIRCHHOFF_BROADBAND_V1'
    assert max(response['v1_rf']['envelope_displacement_m'])>0
    assert not errors,errors
    b.close()
print('PASS real Streamlit component/Python elastic V1 calculation and response')
