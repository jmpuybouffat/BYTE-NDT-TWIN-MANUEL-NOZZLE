from pathlib import Path
from front_ui import operator_front
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);p=b.new_page(viewport={'width':1600,'height':1150});errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 html=operator_front(Path('assets/OUVRIR_TWIN_MANUEL_FR.html').read_text(),Path('assets/MANUEL_TWIN_MANUEL_FR_EN.html').read_text());p.set_content(html)
 f=p.frames[1];f.wait_for_function('!!window.BYTE_NDT?.uiHandoff',timeout=90000);f.locator('#stepButton_prepare').click();f.locator('#manualAuthor').fill('Test <FR/EN>');f.locator('#manualObjective').fill('Unsaved specification');f.locator('#manualAdd').click();f.locator('#manualFrequency2').fill('3.5');f.locator('#addSupplementaryRequirement').click();f.locator('[data-req-field=requirement]').fill('Unfinished requirement')
 f.locator('#stepButton_scan').click();f.wait_for_function('!scatteringState().pending',timeout=90000);f.locator('#record').click();original=f.evaluate('JSON.stringify(samples)');p.locator('#frontEN').click()
 f=p.frames[1];f.wait_for_function('C.language==="EN" && !!window.BYTE_NDT?.uiHandoff',timeout=90000);assert f.evaluate('JSON.stringify(samples)')==original;assert f.locator('#manualAuthor').input_value()=='Test <FR/EN>';assert f.locator('#manualFrequency2').input_value()=='3.5';assert f.locator('[data-req-field=requirement]').input_value()=='Unfinished requirement';assert f.locator('#step_scan').is_hidden() # scan uses operator desk
 assert f.locator('#operatorDesk').is_visible();p.locator('#frontHelp').click();assert p.locator('#guidePane').is_visible();assert f.evaluate('samples.length')==1
 with p.expect_download() as dl:p.locator('#frontDownload').click()
 assert 'Training' in Path(dl.value.path()).read_text()
 p.locator('#frontFR').click();f=p.frames[1];f.wait_for_function('C.language==="FR" && !!window.BYTE_NDT?.uiHandoff',timeout=90000);assert f.evaluate('JSON.stringify(samples)')==original;assert f.locator('#manualObjective').input_value()=='Unsaved specification';assert not errors,errors
 f.locator('#stepButton_flaws').click();f.locator('#instructor').check();f.wait_for_function('!scatteringState().pending',timeout=90000);f.locator('#livingFreeze').click();f.locator('#living_depth_mm').fill('11');f.locator('#livingApply').click();f.wait_for_function('!scatteringState().pending',timeout=90000)
 ref=f.evaluate('JSON.stringify(livingEdit.reference)');p.locator('#frontEN').click();f=p.frames[1];f.wait_for_function('C.language==="EN" && !!window.BYTE_NDT?.uiHandoff',timeout=90000);assert f.evaluate('JSON.stringify(livingEdit.reference)')==ref
 f.locator('#livingRestore').click();f.wait_for_function('!scatteringState().pending',timeout=90000);assert f.evaluate('C.indications.find(d=>d.id===document.getElementById("livingFlaw").value).depth_mm')==10;assert f.evaluate('JSON.stringify(samples)')==original;assert not errors,errors
 print('PASS direct FR -> EN -> FR, current stage, unsaved preparation fields, points and pose retained, guide opens alongside without reset and downloads')
 b.close()
