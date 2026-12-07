import subprocess,sys,time
from playwright.sync_api import sync_playwright
srv=subprocess.Popen([sys.executable,'-m','http.server','8766','-d','C:/tmp/landfix-0707/landing/dist'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1.5)
try:
  with sync_playwright() as p:
    b=p.chromium.launch()
    for lang in ('vi','en'):
        pg=b.new_page(viewport={'width':390,'height':844})
        pg.goto('http://localhost:8766/index.html'); pg.wait_for_timeout(1500)
        if lang=='en':
            pg.click('#langBtn'); pg.wait_for_timeout(500)
        print(lang, pg.evaluate("document.documentElement.lang"))
        def shot(sel,name,idx=0):
            el=pg.locator(sel).nth(idx); el.scroll_into_view_if_needed(); pg.wait_for_timeout(1200)
            el.screenshot(path=f'C:/tmp/landfix-0707/review-landfix/{lang}-{name}.png')
        shot('#mg-path li.step','buoc1-chi-tiet-can',0)
        btn=pg.locator('#mg-path li.step').nth(0).get_by_text('Mini app'); btn.click(); pg.wait_for_timeout(1500)
        shot('#mg-path li.step','buoc1-mini-app-chi-tiet-can',0)
        shot('#mg-path li.step','buoc2-premium',1)
        shot('section.more .mt','tab-trang-mg-premium')
        shot('section.stats.stw, .stw','dashboard-premium') if False else shot('.stw .stt','dashboard-premium')
        pg.locator('.ptab').nth(1).scroll_into_view_if_needed(); pg.locator('.ptab').nth(1).click(); pg.wait_for_timeout(400)
        shot('#plan-pre','the-premium')
    b.close()
finally:
    srv.terminate()
