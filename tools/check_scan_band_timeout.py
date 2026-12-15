"""A missing planning reply must release retry without changing records."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from front_ui import operator_front
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page();page.clock.install();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_content(operator_front(Path('assets/OUVRIR_TWIN_MANUEL_FR.html').read_text(),Path('assets/MANUEL_TWIN_MANUEL_FR_EN.html').read_text()))
 f=page.frames[1];f.wait_for_function('!!window.BYTE_NDT?.scanBandPreparation');f.evaluate("BYTE_NDT.manualWorkflow.show('prepare')")
 before=f.evaluate('JSON.stringify(samples)');f.locator('#scanBandCompute').click();assert f.locator('#scanBandCompute').is_disabled()
 page.clock.fast_forward(91000);assert not f.locator('#scanBandCompute').is_disabled();assert 'Aucune réponse reçue' in f.locator('#scanBandStatus').inner_text();assert f.evaluate('JSON.stringify(samples)')==before
 f.locator('#scanBandCompute').click();assert f.locator('#scanBandCompute').is_disabled();assert not errors,errors
 print('PASS missing planning response: timed status, retry available, unchanged recorded points')
 b.close()
