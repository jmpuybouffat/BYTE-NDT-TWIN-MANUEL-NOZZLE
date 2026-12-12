"""Same-process controller API, including commands with the scan view hidden.

No headset or remote transport is tested. Start Streamlit on port 8510 first.
"""
import asyncio,os
from pathlib import Path
from playwright.async_api import async_playwright


async def main():
    root=Path(__file__).resolve().parents[1]
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        page=await browser.new_page(viewport={'width':1550,'height':1150});errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        await page.goto(os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8510'))
        await page.get_by_text('Reprendre un dossier JSON / Resume an examination JSON',exact=True).click()
        await page.locator('input[type=file]').first.set_input_files(str(root/'assets'/'BYTE_NDT_MANUAL_WALL_3D_DEMO.json'))
        await page.get_by_role('button',name='Reprendre ce dossier / Resume this dossier').click()
        for _ in range(160):
            frame=next((f for f in page.frames if f.name=='twinFrame'),None)
            try:
                if frame and await frame.evaluate('!!window.BYTE_NDT?.elasticOperator?.active && samples.length===4 && !!BYTE_NDT.manualExam.getRF'):break
            except Exception:pass
            await page.wait_for_timeout(250)
        else:raise AssertionError('Physical controller API did not initialise')
        assert await frame.evaluate("document.getElementById('operatorDesk').hidden")
        await frame.evaluate("window.physicalEvents=[];window.addEventListener('bytendt:manual-vr-state',e=>physicalEvents.push(e.detail))")
        result=await frame.evaluate("BYTE_NDT.manualExam.setPose({azimuth_deg:-50,z_mm:-100,heading_deg:0})")
        assert result['accepted'] and result['state']['elastic_3d']['recordable']
        assert result['state']['raw_events'] is None
        assert await frame.evaluate("document.getElementById('operatorDesk').hidden")
        assert await frame.evaluate("(()=>{const a=BYTE_NDT.manualExam.getRF(),v=a.rf_displacement_m[0];a.rf_displacement_m[0]=99;return BYTE_NDT.manualExam.getRF().rf_displacement_m[0]===v;})()")
        streamed=await frame.evaluate("BYTE_NDT.manualExam.streamPose({azimuth_deg:-50,z_mm:-100.5,heading_deg:0})")
        assert streamed['accepted'] and streamed['state']['pending'] and not streamed['state']['elastic_3d']['recordable']
        assert await frame.evaluate("(()=>{try{BYTE_NDT.manualExam.getRF();return false;}catch(e){return e.message==='RF_NOT_CURRENT';}})()")
        sample=await frame.evaluate('BYTE_NDT.manualExam.record()')
        assert sample['elastic_3d_rf']['pose']['z_mm']==-100.5
        assert 'ONE_INNER_REFLECTION' in sample['signal_model']
        display=await frame.evaluate('BYTE_NDT.manualExam.setRFDisplayRangePm(5)')
        assert display['amplitude_display_max_pm']==5 and display['amplitude_display_max_percent'] is None
        stopped=await frame.evaluate('BYTE_NDT.manualExam.stop()')
        assert stopped['raw_events'] is None and stopped['elastic_3d']['active']
        assert await frame.evaluate("(()=>{try{BYTE_NDT.manualExam.setDisplayRange(100);return false;}catch(e){return e.message==='USE_SET_RF_DISPLAY_RANGE_PM';}})()")
        assert await frame.evaluate('physicalEvents.length>0 && physicalEvents.every(e=>!!e.elastic_3d && e.raw_events===null)')
        previous_count=await frame.evaluate('samples.length')
        await frame.evaluate('window.validIndications=JSON.stringify(C.indications);C.indications.forEach(f=>f.enabled=false)')
        assert await frame.evaluate("(()=>{try{BYTE_NDT.manualExam.getRF();return false;}catch(e){return true;}})()")
        assert not (await frame.evaluate('BYTE_NDT.manualExam.getState()'))['elastic_3d']['recordable']
        assert await frame.evaluate("(async()=>{try{await BYTE_NDT.manualExam.record();return false;}catch(e){return true;}})()")
        assert await frame.evaluate('samples.length')==previous_count
        await frame.evaluate('C.indications=JSON.parse(window.validIndications)')
        recovered=await frame.evaluate('BYTE_NDT.manualExam.record()')
        assert recovered['elastic_3d_rf']['rf_displacement_m']==sample['elastic_3d_rf']['rf_displacement_m']
        assert not errors,errors
        print('PASS hidden-view setPose/streamPose/getRF/record; no stale RF or scalar-ready event; RF copies cannot mutate the live result')
        await browser.close()


if __name__=='__main__':asyncio.run(main())
