from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':390,'height':844}, device_scale_factor=2)
    pg.goto('https://staging.truenest.vn/s/UI1o9Udp5dRj', wait_until='networkidle')
    pg.wait_for_timeout(800)
    pg.screenshot(path='ui/mock-bookall-2026-12-08/_real_list.png')
    open('ui/mock-bookall-2026-12-08/_real.html','w',encoding='utf-8').write(pg.content())
    print(pg.evaluate("[...document.querySelectorAll('.view')].map(v=>v.className+'|'+v.id+'|'+v.hidden)"))
    b.close()
