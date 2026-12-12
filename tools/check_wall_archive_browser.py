"""Native JSON restore and standalone read-only replay; no new RF calculation.

Run python -m tools.check_wall_archive_browser with Streamlit on port 8510.
"""
import json,os,re
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    root=Path(__file__).resolve().parents[1]
    path=root/'assets'/'BYTE_NDT_MANUAL_WALL_3D_DEMO.json';data=json.loads(path.read_text())
    with sync_playwright() as w:
        browser=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1550,'height':1150});errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8510'))
        page.get_by_text('Reprendre un dossier JSON / Resume an examination JSON',exact=True).click()
        page.locator('input[type=file]').first.set_input_files(str(path))
        page.get_by_role('button',name='Reprendre ce dossier / Resume this dossier').click()
        frame=None
        for _ in range(160):
            frame=next((f for f in page.frames if f.name=='twinFrame'),None)
            try:
                if frame and frame.evaluate("typeof samples!=='undefined' && samples.length===4 && document.getElementById('stepButton_report').getAttribute('aria-current')==='step'"):break
            except Exception:pass
            page.wait_for_timeout(250)
        else:raise AssertionError('Saved dossier did not open directly in review')
        page.get_by_text('Moteur 3D avec sabot — validation / 3D wedge engine — validation',exact=True).click()
        assert page.get_by_role('checkbox',name='Inclure les trajets réfléchis sur la paroi intérieure (validation) / Include inner-wall reflected paths (validation)',exact=True).is_checked()
        frame.locator('#reviewPoint').select_option('0')
        frame.locator('#archivedRFMode').select_option('rf')
        frame.locator('#archivedRFFamily').select_option('RR')
        frame.locator('#archivedRFPhysicalRange').select_option('0.1')
        assert frame.evaluate('samples[0].elastic_3d_rf')==data['manual_scan']['samples'][0]['elastic_3d_rf']
        assert '3D' in frame.locator('#workflowEngineTitle').inner_text()
        assert frame.locator('#compareRecordedMaximum').is_disabled()
        bright=frame.evaluate("""()=>{const p=document.getElementById('reviewBscan').getContext('2d').getImageData(120,40,2,145).data;let n=0;for(let i=0;i<p.length;i+=4)if(p[i]>30)n++;return n;}""")
        assert bright>10,'Saved 3D RF was not rendered in the B-scan'
        box=frame.locator('#reviewBscan').bounding_box()
        frame.locator('#reviewBscan').click(position={'x':608.75/720*box['width'],'y':100/240*box['height']})
        assert frame.locator('#reviewPoint').input_value()=='3'
        frame.locator('#reviewPoint').select_option('0');frame.locator('#archivedRFPhysicalRange').select_option('0.1')
        assert frame.evaluate('samples[0].elastic_3d_rf')==data['manual_scan']['samples'][0]['elastic_3d_rf']
        with page.expect_download() as downloaded:frame.locator('#exportDetailedManualReport').click()
        report=Path(downloaded.value.path()).read_text()
        assert 'data:image/png;base64,' in report and 'ONE_INNER_REFLECTION' in report
        assert 'Calcul scalaire direct' not in report
        assert frame.evaluate('samples[0].elastic_3d_rf')==data['manual_scan']['samples'][0]['elastic_3d_rf']
        frame.locator('#recordReview').screenshot(path='/workspace/exports/wall_3d_review_fr.png')
        standalone=browser.new_page();standalone.on('pageerror',lambda e:errors.append(str(e)))
        html=(root/'assets'/'OUVRIR_TWIN_MANUEL_FR.html').read_text()
        html=re.sub(r'/\*CONFIG_START\*/.*?/\*CONFIG_END\*/',lambda _: '/*CONFIG_START*/'+json.dumps(data,ensure_ascii=True).replace('<','\\u003c')+'/*CONFIG_END*/',html,count=1,flags=re.S)
        standalone.set_content(html);standalone.wait_for_function("typeof samples!=='undefined' && samples.length===4")
        standalone.locator('#stepButton_scan').click();assert standalone.locator('#record').is_disabled()
        standalone.locator('#stepButton_report').click();standalone.locator('#reviewPoint').select_option('0')
        standalone.locator('#archivedRFFamily').select_option('RR');standalone.locator('#archivedRFPhysicalRange').select_option('0.1')
        assert standalone.evaluate('samples[0].elastic_3d_rf')==data['manual_scan']['samples'][0]['elastic_3d_rf']
        assert not errors,errors
        print('PASS native restore opens review, restores wall mode and retains every RF family; standalone replays unchanged RF and blocks new calculations')
        browser.close()


if __name__=='__main__':main()
