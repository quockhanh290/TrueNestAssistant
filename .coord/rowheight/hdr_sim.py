from playwright.sync_api import sync_playwright
B="http://127.0.0.1:8791"
with sync_playwright() as pw:
    br=pw.chromium.launch()
    for p in ["/admin","/canxem","/listings"]:
        pg=br.new_page(viewport={"width":430,"height":932},color_scheme="dark")
        pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent=':root{--tg-safe-area-inset-top:59px !important;--tg-content-safe-area-inset-top:48px !important}';document.head.appendChild(s)})")
        pg.goto(f"{B}/v2{p}?demo=1&broker_id=8214732977",wait_until="networkidle"); pg.wait_for_timeout(1200)
        print(p,pg.evaluate("""()=>{const h=document.querySelector('[data-page-header]'),t=h.querySelector('[data-page-title]');const r=h.getBoundingClientRect(),tr=t.getBoundingClientRect();const cs=getComputedStyle(h);return {h:r.height,pad:cs.paddingTop,titleTop:tr.top,titleH:tr.height,txt:t.textContent}}"""))
