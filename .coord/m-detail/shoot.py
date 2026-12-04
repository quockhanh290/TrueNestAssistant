"""BROKERKHO-DETAIL (04/12): chụp 390px /m/<tên> -> chạm căn -> chi tiết + form đặt lịch, nút lọc, chọn để so sánh, sáng + tối.
Chạy trong worktree:  python .coord/m-detail/shoot.py [tag]
DB demo tạm .coord/m-detail/demo.db (scripts/dev/seed_demo.py), webapp cổng 8131. Không đụng DB thật.
"""
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
DB = HERE / "demo.db"
TAG = sys.argv[1] if len(sys.argv) > 1 else "anh"
OUT = HERE / TAG
OUT.mkdir(exist_ok=True)
PORT = 8131
BROKER = 900000101


def wait_port(port, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.3)
    return False


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if DB.exists():
        DB.unlink()
    import seed_demo
    res = seed_demo.seed(str(DB), quiet=True)
    os.environ["BOT_DB_PATH"] = str(DB)
    import db
    db.update_broker(BROKER, tier="premium", tier_expires_at=time.time() + 90 * 86400, path=str(DB))
    from db import broker_page as bp
    page = bp.get_or_create_page(BROKER, path=str(DB))
    slug = page["slug"]
    env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
               TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", RENTER_BOT_USERNAME="truenest_sale_stagingbot", TRUENEST_LOG_DIR=str(HERE / "logs"))
    srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                           stdout=open(HERE / "server.log", "w"), stderr=subprocess.STDOUT)
    notes = {"slug": slug}
    try:
        if not wait_port(PORT):
            raise SystemExit("webapp khong len")
        base = "http://127.0.0.1:%d" % PORT
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for scheme in ("light", "dark"):
                tag = "sang" if scheme == "light" else "toi"
                ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                          is_mobile=True, has_touch=True, color_scheme=scheme)
                page = ctx.new_page()
                errs = []
                page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: errs.append(str(e)))
                page.goto("%s/m/%s" % (base, slug), wait_until="load")
                page.wait_for_timeout(1200)
                page.screenshot(path=str(OUT / ("01-m-danh-sach-%s.png" % tag)))
                n_all = page.evaluate("() => [...document.querySelectorAll('.v3-lr')].filter(r => !r.hidden).length")
                # nút lọc
                page.click("[data-filter]")
                page.wait_for_timeout(400)
                page.screenshot(path=str(OUT / ("02-bang-loc-%s.png" % tag)))
                page.click('[data-f-price="8-15"]')
                page.wait_for_timeout(200)
                page.screenshot(path=str(OUT / ("03-bang-loc-chon-%s.png" % tag)))
                page.click("[data-f-apply]")
                page.wait_for_timeout(400)
                page.screenshot(path=str(OUT / ("04-sau-loc-%s.png" % tag)))
                prices = page.evaluate("() => [...document.querySelectorAll('.v3-lr')].filter(r => !r.hidden && !r.closest('[hidden]')).map(r => Number(r.dataset.price))")
                # bỏ lọc rồi chạm căn đầu
                page.click("[data-filter]")
                page.click("[data-f-clear]")
                page.click("[data-f-apply]")
                page.wait_for_timeout(300)
                href = page.get_attribute(".m-group .v3-lr", "href")
                page.click(".m-group .v3-lr")
                page.wait_for_load_state("load")
                page.wait_for_timeout(1500)
                url = page.url
                page.screenshot(path=str(OUT / ("05-chi-tiet-%s.png" % tag)))
                page.screenshot(path=str(OUT / ("06-chi-tiet-ca-trang-%s.png" % tag)), full_page=True)
                body = page.content()
                # form đặt lịch (phần 1+2): cuộn tới form, chụp khung nhìn
                page.locator('form[data-form="book"]').scroll_into_view_if_needed()
                page.wait_for_timeout(300)
                page.screenshot(path=str(OUT / ("07-form-dat-lich-%s.png" % tag)))
                # lưu căn (phần 4): bấm «Lưu căn» trên chi tiết, chụp đầu trang
                page.evaluate("() => window.scrollTo(0, 0)")
                page.click("[data-m-save]")
                page.wait_for_timeout(300)
                page.screenshot(path=str(OUT / ("10-da-luu-%s.png" % tag)))
                save_label = page.text_content("[data-m-save]")
                back = page.get_attribute(".backbar a", "href")
                page.click(".backbar a")
                page.wait_for_load_state("load")
                page.wait_for_timeout(600)
                back_to = page.url
                # danh sách đã lưu (phần 4)
                page.screenshot(path=str(OUT / ("11-dong-can-da-luu-%s.png" % tag)))
                saved_row = page.text_content("[data-saved-open]")
                page.click("[data-saved-open]")
                page.wait_for_timeout(400)
                page.screenshot(path=str(OUT / ("12-bang-can-da-luu-%s.png" % tag)))
                saved_rows = page.evaluate("() => document.querySelectorAll('[data-saved-list] .v3-lr').length")
                page.click("[data-saved-sheet] [data-close]")
                # so sánh (phần 3): bật chế độ chọn, chọn 2 căn, chụp nút đáy, mở bảng so sánh
                page.click("[data-cmp-toggle]")
                rows = page.locator(".m-group .v3-lr:visible")
                rows.nth(0).click()
                rows.nth(1).click()
                page.wait_for_timeout(300)
                page.screenshot(path=str(OUT / ("08-chon-so-sanh-%s.png" % tag)))
                cmp_label = page.text_content("[data-cmp-go]")
                page.click("[data-cmp-go]")
                page.wait_for_load_state("load")
                page.wait_for_timeout(1200)
                cmp_url = page.url
                page.screenshot(path=str(OUT / ("09-bang-so-sanh-%s.png" % tag)))
                cmp_cols = page.evaluate("() => document.querySelectorAll('.cmp thead th a').length")
                notes[tag] = {"rows_shown": n_all, "prices_after_8_15": prices, "row_href": href, "detail_url": url,
                              "back_href": back, "back_to": back_to, "console_errors": errs,
                              "has_book_form": '<form data-form="book"' in body, "cmp_label": cmp_label,
                              "cmp_url": cmp_url, "cmp_cols": cmp_cols,
                              "save_label": save_label, "saved_row": saved_row, "saved_rows": saved_rows}
                ctx.close()
            browser.close()
        (OUT / "notes.json").write_text(json.dumps(notes, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(notes, ensure_ascii=False, indent=1))
    finally:
        srv.terminate()
        srv.wait(timeout=10)


if __name__ == "__main__":
    main()
