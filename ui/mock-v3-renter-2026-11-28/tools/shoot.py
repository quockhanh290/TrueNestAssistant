"""Chup + kiem mau v3 khach thue 28/11. Chay tu thu muc goc worktree: python ui/mock-v3-renter-2026-11-28/tools/shoot.py
May chu tinh tai 127.0.0.1 (cong ngau nhien) phuc vu goc worktree de mau doc duoc webapp/static/v3/tokens.css.
Kiem: (a) khong ma hex trong mock.html/r3.css/r3.js (b) khong URL ngoai trong tep va khong request ngoai 127.0.0.1
(c) khoi data-q=main nam tron khung dau 390x844 tru nut day (d) <=2 nut day, khong tab bar/FAB (e) khong tran ngang
(f) anh khong vo, khong loi JS, phong da nap. Anh 390x844 CSS, ti le 2x -> png/."""
import functools
import http.server
import pathlib
import re
import sys
import threading

HERE = pathlib.Path(__file__).resolve().parent.parent
ROOT = HERE.parent.parent
SHOTS = [  # (so, slug man, ten tep) -> sang + toi, tieng Viet
    ('01', 'me', 'trang-chinh'), ('02', 'language', 'ngon-ngu'), ('03', 'privacy', 'rieng-tu'), ('04', 'profile', 'ho-so'),
    ('05a', 'request', 'nhu-cau-sua'), ('05b', 'request-locked', 'nhu-cau-da-khoa'), ('06', 'offers', 'de-xuat'),
    ('07', 'home', 'chi-tiet-can'), ('08', 'schedule', 'chon-gio-ranh'), ('09', 'booked', 'lich-da-dat'),
    ('10', 'contacts', 'ai-co-so'), ('11', 'debrief', 'hoi-sau-xem'), ('12', 'kept', 'can-da-ung'), ('13', 'kho', 'kho-can-khop'),
    ('14', 'history', 'lich-su'), ('15', 'deal', 'can-cua-ban'),
]
EXTRA = [  # (so, slug, ten, state, lang, theme)
    ('18', 'offers', 'de-xuat-dang-tai', 'loading', 'vi', 'light'), ('19', 'offers', 'de-xuat-rong', 'empty', 'vi', 'light'),
    ('20', 'offers', 'de-xuat-loi-mang', 'error', 'vi', 'light'), ('21', 'offers', 'de-xuat-het-phien', 'expired', 'vi', 'light'),
    ('16', 'offers', 'de-xuat-tieng-anh', 'ok', 'en', 'light'), ('16', 'offers', 'de-xuat-tieng-anh', 'ok', 'en', 'dark'),
    ('17', 'me', 'trang-chinh-tieng-anh', 'ok', 'en', 'light'),
]
HEX = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![0-9a-zA-Z_-])")
URL = re.compile(r"https?://[^\s\"'<>)]+")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    fails, rows = [], []
    for name in ('mock.html', 'r3.css', 'r3.js'):
        t = (HERE / name).read_text(encoding='utf-8')
        t = t.replace('href="#', 'href="').replace("id=\"i-", "id=\"")
        if HEX.search(t):
            fails.append((name, 'hex', HEX.search(t).group(0)))
        if URL.search(t):
            fails.append((name, 'url', URL.search(t).group(0)))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/ui/%s/mock.html' % (srv.server_address[1], HERE.name)
    out = HERE / 'png'
    out.mkdir(exist_ok=True)
    jobs = [(n, slug, fn, 'ok', 'vi', th) for n, slug, fn in SHOTS for th in ('light', 'dark')] + EXTRA
    only = sys.argv[1] if len(sys.argv) > 1 else None
    if only:
        jobs = [j for j in jobs if j[0] == only]
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for n, slug, fn, st, lang, th in jobs:
            ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
            pg = ctx.new_page()
            errs, reqs = [], []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('request', lambda r: reqs.append(r.url))
            pg.goto('%s?s=%s&theme=%s&state=%s&lang=%s' % (base, slug, th, st, lang))
            pg.wait_for_selector('body[data-ready="1"]', state='attached')
            pg.evaluate('document.fonts.ready.then(()=>1)')
            pg.wait_for_timeout(150)
            info = pg.evaluate("""()=>{const q=document.querySelector('[data-q=main]');const b=q?q.getBoundingClientRect():null;
              const bar=document.querySelector('.bbar');const bh=bar?bar.getBoundingClientRect().height:0;
              return {qb:b?b.bottom:null,bar:bh,h:innerHeight,btn:document.querySelectorAll('.bbar .bb').length,
                tab:document.querySelectorAll('.tabbar,.fab,nav.tabs').length,sw:document.documentElement.scrollWidth,
                miss:[...document.querySelectorAll('img')].filter(i=>!i.complete||i.naturalWidth===0).length,
                font:document.fonts.check('600 16px "Be Vietnam Pro"')&&![...document.fonts].some(f=>f.status==='error')}}""")
            tag = '%s-%s/%s/%s/%s' % (n, fn, st, lang, th)
            if info['qb'] is None:
                fails.append((tag, 'q', 'khong co data-q=main'))
            elif info['qb'] > info['h'] - info['bar']:
                fails.append((tag, 'q', 'cau hoi chinh day %d > %d' % (info['qb'], info['h'] - info['bar'])))
            if info['btn'] > 2 or info['tab']:
                fails.append((tag, 'bar', 'nut day %d, tab %d' % (info['btn'], info['tab'])))
            if info['sw'] > 390:
                fails.append((tag, 'tran', 'scrollWidth %d' % info['sw']))
            if info['miss']:
                fails.append((tag, 'anh', '%d anh vo' % info['miss']))
            if not info['font']:
                fails.append((tag, 'phong', 'chua nap phong'))
            ext = [u for u in reqs if not u.startswith('http://127.0.0.1')]
            if ext:
                fails.append((tag, 'url-ngoai', ext[0]))
            if errs:
                fails.append((tag, 'js', errs[0][:100]))
            rows.append('%-46s q_day=%4s nut_day=%d' % (tag, None if info['qb'] is None else int(info['qb']), info['btn']))
            pg.screenshot(path=str(out / ('%s-%s-%s.png' % (n, fn, 'sang' if th == 'light' else 'toi'))))
            ctx.close()
        br.close()
    srv.shutdown()
    print('\n'.join(rows))
    print('ANH: %d   LOI: %d' % (len(jobs), len(fails)))
    for f in fails:
        print('LOI', f)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
