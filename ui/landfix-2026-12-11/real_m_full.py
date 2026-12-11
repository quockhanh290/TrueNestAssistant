"""Thẻ «Trang môi giới cá nhân» (mkho) của landing: chụp lại từ /m/ THẬT (LANDING B, 06/12).
Sửa các lỗi của bộ ảnh cũ: chạm dòng nào thì mở đúng căn đó (toạ độ chạm đo từ phần tử thật), danh sách có nhóm
«Căn nổi bật» ở khung đầu (tổng = số căn trên đầu trang), địa chỉ/nút liên hệ là của /m/ hiện tại, có bản tiếng Anh.
Luồng: danh sách -> chạm căn nổi bật đầu -> chi tiết -> chạm «Lưu căn» -> đã lưu -> chạm «Danh sách» -> danh sách có
dòng «Căn đã lưu (1)» -> chạm dòng đó -> bảng căn đã lưu.
DB demo tạm (scripts/dev/seed_demo.py) trong thư mục tạm, webapp DEV tự bật trên cổng trống và tự tắt khi xong.
Ra: v8/shots_mk/mk-<man>[-en][-toi].jpg (khung 390x820, rộng 540) + v8/shots_mk/real.json (toạ độ chạm, chữ đọc được).
Chạy trong worktree:  python ui/mock-landing-2026-11-29/v8/real_mk.py
"""
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

V8 = Path(__file__).resolve().parent
ROOT = V8.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
OUT = V8 / "shots_full"   # LANDFIX 11/12: ghi de bo anh cu cua real_mk.py (selector cu .v3-lr khong con vi /m/ moi dung the cuon ngang .m-ft__c)
OUT.mkdir(exist_ok=True)
W, H, OW = 390, 820, 540
BROKER = 900000101
BOX = """e=>{const r=e.getBoundingClientRect();return [r.left/innerWidth,r.top/innerHeight,r.width/innerWidth,r.height/innerHeight]}"""


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_port(port, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.3)
    return False


def box(pg, sel):
    loc = pg.locator(sel).first
    assert loc.is_visible(), sel
    loc.scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    b = loc.evaluate(BOX)
    assert 0 <= b[1] and b[1] + b[3] <= 1, (sel, b)          # chạm phải nằm trong khung chụp
    return [round(v, 4) for v in b]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    tmp = Path(tempfile.mkdtemp(prefix="real_mk_"))
    dbp = tmp / "demo.db"
    import seed_demo
    res = seed_demo.seed(str(dbp), quiet=True)
    os.environ["BOT_DB_PATH"] = str(dbp)
    import db
    db.update_broker(BROKER, tier="premium", tier_expires_at=time.time() + 90 * 86400, path=str(dbp))
    from db import broker_page as bp
    slug = bp.get_or_create_page(BROKER, path=str(dbp))["slug"]
    port = free_port()
    # cổng nhóm thử nghiệm (mặc định bật) đóng /m/ của MG mẫu ngoài nhóm: tắt riêng cho máy chủ tạm này
    env = dict(os.environ, GROUPGATE_ENABLED="false", BOT_DB_PATH=str(dbp), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(port),
               TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", RENTER_BOT_USERNAME="truenest_sale_stagingbot", TRUENEST_LOG_DIR=str(tmp / "logs"))
    srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                           stdout=open(tmp / "server.log", "w"), stderr=subprocess.STDOUT)
    notes = {"slug": slug}
    try:
        assert wait_port(port), "webapp khong len"
        base = "http://127.0.0.1:%d" % port
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            for lang in ("vi", "en"):
                for scheme in ("light", "dark"):
                    sfx = ("-en" if lang == "en" else "") + ("-toi" if scheme == "dark" else "")
                    cx = br.new_context(viewport={"width": W, "height": H}, device_scale_factor=OW / W,
                                        is_mobile=True, has_touch=True, color_scheme=scheme)
                    pg = cx.new_page()
                    errs = []
                    pg.on("pageerror", lambda e: errs.append(str(e)))
                    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                    run, taps = {}, {}

                    def shot(name):
                        im = Image.open(io.BytesIO(pg.screenshot(type="png"))).convert("RGB")
                        im = im.resize((OW, round(OW * H / W)), Image.LANCZOS)
                        im.save(OUT / ("mk-%s%s.jpg" % (name, sfx)), "JPEG", quality=80)

                    pg.goto("%s/m/%s%s" % (base, slug, "?lang=en" if lang == "en" else ""), wait_until="load")
                    pg.wait_for_timeout(1500)
                    groups = pg.evaluate("""() => [...document.querySelectorAll('.m-group')].map(g =>
                        [g.dataset.group, g.querySelector('.tn-sec span').textContent.trim(), +g.querySelector('.kh-n').textContent,
                         g.querySelectorAll('.v3-lr').length])""")
                    run["groups"] = groups
                    run["head"] = pg.inner_text("body")[:160]
                    assert groups and groups[0][0] == "featured", (groups, pg.url, pg.inner_text("body")[:600])
                    pg.evaluate("document.querySelectorAll('[data-ft-track]').forEach(e=>e.scrollLeft=0)")
                    im = Image.open(io.BytesIO(pg.screenshot(type="png", full_page=True))).convert("RGB")
                    im = im.resize((OW, round(OW * im.height / im.width)), Image.LANCZOS)   # LANDFIX 11/12 lan 5: bug cu chia cho W (390) thay vi im.width (540) lam anh keo doc 1,385 lan
                    im.save(OUT / ("mk-full%s.jpg" % sfx), "JPEG", quality=80)
                    print("FULL", sfx, im.size, flush=True)
                    cx.close()
                    continue
                    print("GROUPS",groups,flush=True); print(pg.evaluate("document.querySelector('.m-group').outerHTML.slice(0,700)"),flush=True)
                    first = ".m-group[data-group=featured] .m-ft__c"
                    run["row_text"] = pg.locator(first).first.inner_text()
                    taps["list"] = box(pg, first)
                    shot("list")
                    pg.locator(first).first.click()
                    pg.wait_for_load_state("load")
                    pg.wait_for_timeout(1500)
                    run["detail_url_after_tap"] = pg.url
                    if lang == "en" and "lang=en" not in pg.url:
                        # /m/ 06/12: href của dòng (webapp/broker_page.py _row) không mang ?lang=en nên chạm từ danh sách
                        # tiếng Anh mở chi tiết tiếng Việt. Ảnh bản Anh mở đúng trang chi tiết đó với ?lang=en (trang có sẵn
                        # nút EN); lỗi app báo điều phối riêng.
                        pg.goto(pg.url + "?lang=en", wait_until="load")
                        pg.wait_for_timeout(1500)
                    run["detail_text"] = pg.inner_text("body")[:900]
                    taps["detail"] = box(pg, "[data-m-save]")
                    shot("detail")
                    pg.click("[data-m-save]")
                    pg.wait_for_timeout(400)
                    taps["saved"] = box(pg, ".backbar a")
                    shot("saved")
                    pg.click(".backbar a")
                    pg.wait_for_load_state("load")
                    pg.wait_for_timeout(1200)
                    taps["back"] = box(pg, "[data-saved-open]")
                    run["saved_open"] = pg.text_content("[data-saved-open]").strip()
                    shot("back")
                    pg.click("[data-saved-open]")
                    pg.wait_for_timeout(500)
                    run["sheet_text"] = pg.locator("[data-saved-sheet]").inner_text()[:400]
                    shot("sheet")
                    run["errors"] = errs
                    notes[lang + "-" + scheme] = {"taps": taps, "run": run}
                    print(lang, scheme, json.dumps(run, ensure_ascii=False)[:600])
                    assert not errs, errs
                    cx.close()
            br.close()
        (OUT / "real.json").write_text(json.dumps(notes, ensure_ascii=False, indent=1), encoding="utf-8")
    finally:
        srv.terminate()
        srv.wait(timeout=10)


if __name__ == "__main__":
    main()


