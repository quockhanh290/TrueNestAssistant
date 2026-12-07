"""Chụp màn app từ mock đã duyệt trên landing (dữ liệu minh hoạ), trạng thái cuối (reduced motion).
Chạy: python landing/build.py --target staging --out <DIST>; python ui/invite-post-2026-12-07/tools/capture_screens.py <DIST>/index.html
"""
import pathlib, sys
from playwright.sync_api import sync_playwright
OUT = pathlib.Path(__file__).resolve().parent.parent / "screens"
SHOTS = {  # tên: (khối mock thứ mấy trên trang chủ, tab thứ mấy)
    "1-bot-dang-can": (0, 0),
    "2-bot-khop-khach": (1, 0), "2-app-chon-khach": (1, 1),
    "3-trang-khach-nhan": (2, 1),
    "4-bot-lich-xem": (3, 0), "4-app-lich-xem": (3, 1),
}
TOP = {"1-app-tin-can-dau": (0, 1), "3-trang-khach-nhan-dau": (2, 1)}  # cuộn khung trong về đầu
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=3, reduced_motion="reduce")
    pg = ctx.new_page(); pg.goto("file:///" + sys.argv[1]); pg.wait_for_timeout(1500)
    for name, (vi, tab) in list(SHOTS.items()) + list(TOP.items()):
        v = pg.query_selector_all(".vis")[vi]
        v.scroll_into_view_if_needed(); pg.wait_for_timeout(800)
        if tab:
            v.query_selector_all(".dm-bar button")[tab].click(); pg.wait_for_timeout(1500)
        ph = [p for p in v.query_selector_all(".dm-phone") if p.is_visible()][0]
        if name in TOP:
            ph.evaluate("e=>e.querySelectorAll('.tall').forEach(x=>{x.style.transition='none';x.classList.remove('go')})")
            pg.wait_for_timeout(500)
        ph.screenshot(path=str(OUT / f"{name}.png"), omit_background=True)
        print(name, ph.bounding_box())
    b.close()
