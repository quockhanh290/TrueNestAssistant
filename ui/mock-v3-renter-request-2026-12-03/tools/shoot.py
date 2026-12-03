"""Chup + kiem man 05a Sua nhu cau (them Thoi han thue + Noi that) 03/12. Chay tu thu muc goc worktree: python ui/mock-v3-renter-request-2026-12-03/tools/shoot.py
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
SHOTS = [('05a', 'request', 'nhu-cau-sua')]
EXTRA = [  # (so, slug, ten, state, lang, theme)
    ('05a', 'request', 'nhu-cau-sua-tieng-anh', 'ok', 'en', 'light'),
    ('05a', 'request', 'nhu-cau-sua-cuon', 'ok', 'vi', 'light'),
    ('05a', 'request', 'nhu-cau-sua-mong-muon', 'ok', 'vi', 'light'),
    ('05a', 'request', 'nhu-cau-sua-mong-muon', 'ok', 'vi', 'dark'),
    ('05a', 'request', 'nhu-cau-sua-cuoi-trang', 'ok', 'vi', 'light'),
    ('05a', 'request', 'nhu-cau-sua-mong-muon-tieng-anh', 'ok', 'en', 'light'),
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
            if 'cuon' in fn:
                pg.evaluate("document.getElementById('lease').scrollIntoView({block:'start'});window.scrollBy(0,-60)")
                pg.wait_for_timeout(150)
            if 'mong-muon' in fn:
                pg.evaluate("document.getElementById('wants').scrollIntoView({block:'start'})")
                pg.wait_for_timeout(150)
                w = pg.evaluate("(()=>{const r=document.getElementById('wants').getBoundingClientRect();const b=document.querySelector('.bbar').getBoundingClientRect();return [r.top,r.bottom,b.top]})()")
                rows.append('%-46s wants top=%.0f bottom=%.0f bbar_top=%.0f' % (tag, w[0], w[1], w[2]))
                if w[0] < 0 or w[1] > w[2]:
                    fails.append((tag, 'wants', 'o Mong muon khong tron khung %r' % (w,)))
            if 'cuoi-trang' in fn:
                pg.evaluate("window.scrollTo(0,document.documentElement.scrollHeight)")
                pg.wait_for_timeout(150)
                g = pg.evaluate("(()=>{const f=[...document.querySelectorAll('.page > *')].pop();const b=document.querySelector('.bbar').getBoundingClientRect();return [f.getBoundingClientRect().bottom,b.top]})()")
                rows.append('%-46s cuoi_noi_dung=%.1f dinh_nut_day=%.1f cach=%.1f' % (tag, g[0], g[1], g[1] - g[0]))
                if g[0] > g[1]:
                    fails.append((tag, 'che', 'phan tu cuoi bi nut day che %.1f > %.1f' % (g[0], g[1])))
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
