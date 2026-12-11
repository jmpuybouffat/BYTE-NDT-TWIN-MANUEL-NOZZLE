from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1600,'height':1150});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto('http://127.0.0.1:8514',wait_until='domcontentloaded');page.wait_for_selector('iframe',timeout=60000)
 outer=page.frames[1];outer.wait_for_selector('#frontEN',timeout=90000);twin=outer.locator('#twinFrame').element_handle().content_frame();twin.wait_for_function('!!window.BYTE_NDT?.uiHandoff',timeout=90000)
 twin.locator('#stepButton_scan').click();twin.wait_for_function('!scatteringState().pending',timeout=90000);twin.locator('#record').click();snapshot=twin.evaluate('JSON.stringify(samples)')
 twin.locator('#showSideGuide').click();outer.locator('#guidePane').wait_for(state='visible');guide=outer.locator('#guideFrame').element_handle().content_frame();guide.wait_for_selector('h1#FR',timeout=30000)
 outer_scroll=outer.evaluate('window.scrollY');a=outer.locator('#twinFrame').bounding_box();g=outer.locator('#guidePane').bounding_box();assert g['x']>=a['x']+a['width']-2
 guide.locator('a[href="#EN"]').click();assert guide.url=='about:srcdoc';assert guide.locator('h1#EN').count()==1
 guide.locator('a[href="#FR"]').click();assert guide.url=='about:srcdoc';assert abs(outer.evaluate('window.scrollY')-outer_scroll)<2;assert twin.evaluate('JSON.stringify(samples)')==snapshot
 page.get_by_text('Mode d’emploi formation / étude de cas — Français + English',exact=True).click()
 native=next(f for f in page.frames if f!=guide and f.locator('h1#FR').count() and 'Twin contrôle' in f.locator('h1#FR').inner_text())
 native.locator('a[href="#EN"]').click();assert native.url=='about:srcdoc';assert native.locator('h1#EN').count()==1
 assert twin.evaluate('JSON.stringify(samples)')==snapshot;assert not errors,errors
 outer.locator('body').screenshot(path='/tmp/GUIDE_COTE_A_COTE_VERIFIE.png')
 print('PASS app navigation opens guide beside twin; FR/EN anchors stay inside guide in both viewers; recorded point retained; no recursive Streamlit page')
 b.close()
