"""An unprepared access must never inherit another access's success status."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from front_ui import operator_front
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(operator_front(Path('assets/OUVRIR_TWIN_MANUEL_FR.html').read_text(),Path('assets/MANUEL_TWIN_MANUEL_FR_EN.html').read_text()));f=page.frames[1];f.wait_for_function('!!window.BYTE_NDT?.scanBandPreparation')
 before=f.evaluate('JSON.stringify(samples)')
 f.evaluate("""document.getElementById('scanBandStatus').textContent='Préparation calculée — couverture complète non démontrée.';C.manual_scan_band_plan=null;C.manual_scan.active_surface='BRANCH';C.manual_scan_band_plans={};window.dispatchEvent(new CustomEvent('bytendt:access-changed'));""")
 text=f.locator('#scanBandStatus').inner_text();assert 'Aucune préparation calculée' in text and 'tube secondaire' in text;assert f.locator('#scanBandConfig').is_disabled();assert f.locator('#scanBandConfig option').count()==0;assert f.locator('#bandStartGuide').is_disabled();assert f.evaluate('JSON.stringify(samples)')==before;assert not errors,errors
 print('PASS switching to unprepared branch clears old success status, disables empty list and guide, preserves records');b.close()
