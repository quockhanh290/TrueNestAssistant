"""Chụp một màn mock bất kỳ của landing (window.LSCR, phần lớn là màn mini app v3 / ảnh chụp app thật) vào khung điện thoại.
Chạy: python capture_gallery.py <DIST>/index.html <THƯ_MỤC_RA> key1 key2 ...
"""
import sys
from playwright.sync_api import sync_playwright
page, out, keys = sys.argv[1], sys.argv[2], sys.argv[3:]
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=3, reduced_motion="reduce")
    pg = ctx.new_page(); pg.goto("file:///" + page); pg.wait_for_timeout(1200)
    v = pg.query_selector_all(".vis")[0]; v.scroll_into_view_if_needed(); pg.wait_for_timeout(600)
    v.query_selector_all(".dm-bar button")[1].click(); pg.wait_for_timeout(1500)   # tab Mini app
    ph = [p for p in v.query_selector_all(".dm-phone") if p.is_visible()][0]
    for k in keys:
        ok = pg.evaluate("""([ph,k])=>{const s=ph.querySelector('.scr'); if(!s||!window.LSCR[k]) return false;
            s.innerHTML=window.LSCR[k](); s.querySelectorAll('img').forEach(i=>i.loading='eager');
            s.querySelectorAll('.tall').forEach(t=>{t.style.transition='none';t.classList.remove('go')}); return true}""", [ph, k])
        if not ok: print("bo qua", k); continue
        pg.wait_for_timeout(900)
        ph.screenshot(path=f"{out}/{k}.png", omit_background=True); print(k)
    b.close()
