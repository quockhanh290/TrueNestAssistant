"""H7 07/12: ảnh mẫu khối «Khách xem căn của bạn» trên Dashboard v3 (chèn vào DOM thật) + bản tin sáng.
Chạy từ gốc worktree:  PYTHONIOENCODING=utf-8 python ui/mock-h7-funnel-2026-12-07/shoot.py
Webapp riêng cổng 8131, DB demo tạm trong _work/, tắt khi xong."""
import os, sqlite3, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "wide-2026-12-07"))
import shoot as S                       # dùng lại FAKE_TG, _ctx, _open, wait_port
from playwright.sync_api import sync_playwright

ROOT, PORT = S.ROOT, 8131
BASE = "http://127.0.0.1:%d" % PORT

# Dựng khối bằng chính hàm giao diện đang chạy (U3.tile, UI.sec, UI.note) + khung dòng .v3-lr của danh sách căn.
BUILD_JS = r"""(mode) => {
  const UI = window.TrueNestUI, U3 = window.TrueNestUI3, esc = UI.esc;
  const thumbs = Array.from(document.querySelectorAll('[data-h7-thumb]')).map(x => x.getAttribute('data-h7-thumb'));
  const pill = (t, tone) => '<span class="tn-pill ' + tone + '">' + esc(t) + '</span>';
  const sec = UI.sec('Khách xem căn của bạn');
  if (mode === 'empty') {
    return sec + '<div class="tn-card v3-card" data-h7-funnel>' + UI.note('eye', 'Chưa có khách mở link nào trong khoảng này. Gửi căn cho khách để bắt đầu thấy số.') +
      '<button type="button" class="tn-btn tn-btn--wide" data-h7-send>Gửi căn cho khách</button></div>';
  }
  const t1 = U3.tile({ icon: 'eye', acc: 'blue', label: 'Lượt mở link', value: 46, hint: '' }).replace('<span class="v3-tile__s"></span>',
    '<span class="v3-tile__s">' + pill('+12', 'tn-s-open') + ' so với 7 ngày trước</span>');
  const t2 = U3.tile({ icon: 'phone', acc: 'green', label: 'Bấm liên hệ', value: 9, hint: '6 gọi · 3 Zalo' });
  const t3 = U3.tile({ icon: 'calendar', acc: 'purple', label: 'Đặt lịch xem', value: 2, hint: '' }).replace('class="v3-tile"', 'class="v3-tile" style="grid-column:1/-1"');
  const rows = [
    ['Studio Nguyễn Văn Thoại', 14, 'Giá cao hơn thị trường ~12%'],
    ['Căn 2PN Võ Nguyên Giáp', 9, 'Mới có 3 ảnh'],
    ['Sông Hàn Residence', 6, 'Khách mở nhưng chưa hẹn']
  ].map((r, i) => '<div class="v3-lr" data-h7-row>' +
    '<span class="v3-lr__ph" aria-hidden="true"><span class="v3-lr__ph0">' + UI.ICON.camera(22) + '</span>' + (thumbs[i] ? '<img src="' + esc(thumbs[i]) + '" alt="">' : '') + '</span>' +
    '<span class="v3-lr__b"><span class="v3-lr__l1"><span class="v3-lr__t">' + esc(r[0]) + '</span></span>' +
    '<span class="v3-lr__l2">' + r[1] + ' lượt mở · 0 lịch hẹn · 7 ngày</span>' +
    '<span class="v3-lr__l3">' + pill(r[2], 'tn-s-soon') + '</span></span>' +
    '<span class="v3-lr__side"><span class="v3-lr__pr v3-num">' + r[1] + '</span><span class="v3-age v3-num">lượt mở</span></span></div>').join('');
  return sec + '<div class="v3-tiles" data-h7-funnel>' + t1 + t2 + t3 + '</div>' +
    UI.sec('Xem nhiều, chưa ai đặt lịch') + '<div class="tn-rows">' + rows + '</div>' +
    '<p class="v3-foot">Chỉ đếm số lượt, không biết ai xem. Không tính lượt bạn mở từ mini app.</p>';
}"""

INSERT_JS = r"""([html]) => {
  const t = document.querySelector('[data-tiles]');
  const w = document.createElement('div'); w.setAttribute('data-h7-block', ''); w.innerHTML = html;
  t.after(w);
  const b = w.getBoundingClientRect();
  return w.outerHTML;
}"""


def setup():
    work = (HERE / "_work").resolve()
    work.mkdir(exist_ok=True)
    dbp = work / "demo.db"
    sys.path.insert(0, str(ROOT / "scripts" / "dev"))
    import seed_demo
    res = seed_demo.seed(str(dbp), quiet=True)
    from db import settings as dbs
    with sqlite3.connect(str(dbp)) as c:
        dbs._ensure_tables(c)
        c.execute("INSERT OR REPLACE INTO settings (key, value, updated_at, updated_by) VALUES ('GROUPGATE_ENABLED','false',0,0)")
    env = dict(os.environ, BOT_DB_PATH=str(dbp), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
               TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(work / "logs"))
    return subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def shoot_dash(browser, scheme, mode, fn, thumbs, save_html=False):
    ctx = S._ctx(browser, 390, 844, scheme)
    pg = ctx.new_page()
    S._open(pg, BASE, "/dashboard")
    pg.add_style_tag(content="*,*::before,*::after{animation:none!important;transition:none!important}")
    # gắn ảnh nhỏ vào DOM tạm để BUILD_JS lấy
    pg.evaluate("t => { t.forEach(s => { const e = document.createElement('i'); e.hidden = true; e.setAttribute('data-h7-thumb', s); document.body.appendChild(e); }); }", thumbs)
    html = pg.evaluate(BUILD_JS, mode)
    out = pg.evaluate(INSERT_JS, [html])
    pg.wait_for_timeout(600)
    if save_html:
        (HERE / "block.html").write_text("<!-- khối chèn sau [data-tiles] của /v3/dashboard; dựng bằng U3.tile, UI.sec, UI.note + .v3-lr -->\n" + out, encoding="utf-8")
    # cuộn: khối nằm trọn khung, đầu khung còn thấy hàng ô số cuối
    r = pg.evaluate("""() => { const b = document.querySelector('[data-h7-block]').getBoundingClientRect();
      const sc = document.scrollingElement; const top = b.top + sc.scrollTop; return {top: top, h: b.height, sh: sc.scrollHeight}; }""")
    y = max(0, r["top"] - 90)
    pg.evaluate("y => window.scrollTo(0, y)", y)
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(fn))
    print(fn.name, r, "scrollY", y, flush=True)
    ctx.close()


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    srv = setup()
    try:
        if not S.wait_port(PORT):
            raise SystemExit("webapp không lên")
        time.sleep(2)
        if srv.poll() is not None:
            raise SystemExit("webapp thoát (cổng bận?)")
        with sync_playwright() as pw:
            br = pw.chromium.launch(headless=True)
            ctx = S._ctx(br, 390, 844, "light"); pg = ctx.new_page()
            S._open(pg, BASE, "/listings")
            thumbs = pg.evaluate("Array.from(document.querySelectorAll('a.v3-lr img')).slice(0,3).map(i => i.getAttribute('src'))")
            ctx.close()
            shoot_dash(br, "light", "full", HERE / "01-dashboard-sang.png", thumbs, True)
            shoot_dash(br, "dark", "full", HERE / "02-dashboard-toi.png", thumbs)
            shoot_dash(br, "light", "empty", HERE / "03-dashboard-khoi-rong-sang.png", thumbs)
            shoot_dash(br, "dark", "empty", HERE / "04-dashboard-khoi-rong-toi.png", thumbs)
            for scheme, n in (("light", "05-ban-tin-sang.png"), ("dark", "06-ban-tin-toi.png")):
                c2 = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, color_scheme=scheme)
                p2 = c2.new_page()
                p2.goto((HERE / "bantin.html").as_uri() + "?s=" + scheme)
                p2.wait_for_timeout(500)
                p2.screenshot(path=str(HERE / n))
                c2.close()
            br.close()
    finally:
        srv.terminate()
        srv.wait(timeout=10)


if __name__ == "__main__":
    main()
