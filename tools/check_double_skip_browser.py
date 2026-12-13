"""One end-to-end check of the selected three-reflection RF family."""
import asyncio,json,os
from pathlib import Path
from playwright.async_api import async_playwright


async def main():
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        page=await browser.new_page(ignore_https_errors=True,viewport={'width':1550,'height':1250})
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        url=os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8512');await page.goto(url)
        label='Ouvrir le cas soudure — vue et palpage guidé / Open weld case — view and guided scan'
        root=page
        for _ in range(160):
            root=None
            for candidate in page.frames:
                if await candidate.get_by_role('button',name=label).count():root=candidate;break
            if root:break
            await page.wait_for_timeout(500)
        assert root;await root.get_by_role('button',name=label).click()
        for _ in range(160):
            frame=next((f for f in page.frames if f.name=='twinFrame'),None)
            try:
                if frame and await frame.evaluate('C.indications[0]?.id==="MF_W1" && C.elastic_calibration_session?.references.length===4'):break
            except Exception:pass
            await page.wait_for_timeout(500)
        else:raise AssertionError('Weld case did not load')
        await page.wait_for_timeout(1500)
        frame=next(f for f in page.frames if f.name=='twinFrame')
        await frame.evaluate("BYTE_NDT.manualWorkflow.show('prepare')")
        await root.get_by_text('Moteur 3D avec sabot — validation / 3D wedge engine — validation',exact=True).click()
        await root.get_by_text('Inclure une famille de trajets réfléchis (validation) / Include a reflected-path family (validation)',exact=True).click()
        selector=root.get_by_role('combobox',name='Famille réfléchie par trajet sonde–indication / Reflected family per probe–flaw leg')
        await selector.click();await root.get_by_role('option',name='3 réflexions intérieur/extérieur/intérieur — 2 skips / 3 inner/outer/inner reflections — 2 skips',exact=True).click()
        await frame.wait_for_function('C.elastic_3d_configuration.wall_reflection_count===3',timeout=30000)
        before=await frame.evaluate('samples.length')
        await frame.evaluate("BYTE_NDT.manualWorkflow.show('scan')")
        await frame.wait_for_function('BYTE_NDT.elasticOperator.ready',timeout=900000)
        rf=await frame.evaluate('BYTE_NDT.manualExam.getRF()')
        assert rf['wall_path_statistics']['reflections_per_reflected_leg']==3
        assert rf['model']=='FINITE_3D_CRACK_WEDGE_DIRECT_PLUS_THREE_WALL_REFLECTIONS_PER_LEG_V1'
        assert rf['time_us'][-1]>40
        raw=await frame.evaluate('JSON.stringify(BYTE_NDT.manualExam.getRF().rf_displacement_m)')
        await frame.locator('#elasticDisplayTreatment').select_option('RAW')
        await frame.locator('#elasticFamily').select_option('RR')
        assert await frame.evaluate('JSON.stringify(BYTE_NDT.manualExam.getRF().rf_displacement_m)')==raw
        assert '3' in await frame.locator('#elasticFamilyHelp').inner_text()
        await frame.locator('#record').click()
        assert await frame.evaluate('samples.length')==before+1
        saved=await frame.evaluate('samples.at(-1)')
        assert saved['signal_model']==rf['model']
        assert saved['elastic_3d_rf']['pose']==rf['pose']
        assert saved['calibration_analysis']['status']=='NUMERICAL_ELASTIC_GAIN_APPLIED'
        assert all(saved['calibration_analysis']['supported'])
        assert not errors,errors
        Path('/workspace/exports/DOUBLE_SKIP_BROWSER_CHECKS.json').write_text(json.dumps({'tested_url':url,'model':rf['model'],'reflections_per_selected_leg':3,'raw_RF_unchanged':True,'recorded_pose_matches':True,'calibration_no_extrapolation':True,'evaluation_seconds':rf['evaluation_seconds'],'errors':errors},indent=2))
        print('PASS selected double-skip RF, raw display, correct recorded pose and bounded calibration',flush=True)
        await browser.close()


if __name__=='__main__':asyncio.run(main())
