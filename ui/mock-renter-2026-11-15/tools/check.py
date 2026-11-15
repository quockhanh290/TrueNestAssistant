"""Chup anh 390x844 (sang/toi, ok + rong) va kiem cac man mau 15/11. Chay: python tools/check.py [--no-shots]
Kiem: (a) khong ma hex trong HTML/CSS mau moi  (b) moi state co mat va chi state do hien  (c) data-q=main nam tron trong khung dau
(tru thanh nut day)  (d) <=2 nut trong .actionbar, khong tab bar/FAB  (e) khong URL ngoai, khong loi JS  (f) so anh/thanh phan toi thieu."""
import re
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCREENS = {  # slug -> (states, {selector: toi thieu}, shots)
    'request': (('ok', 'empty'), {'img': 3, '.spec': 3, '.chip': 8, '.band15': 1, '.avatar': 0}),
    'profile': (('ok', 'empty'), {'.avatar': 1, '.spec': 6, '.band15': 1, '.grow': 3}),
    'privacy': (('ok', 'empty'), {'img': 3, '.grow': 4, '.chip': 2}),
    'history': (('ok', 'empty'), {'img': 5, '.tile': 3, '.r15': 5, '.chip': 5}),
    'kept': (('ok', 'empty'), {'img': 3, '.price': 1, '.chip': 3}),
    'contacts': (('ok', 'empty'), {'.avatar': 4, 'img': 5, '.chip': 4, '.bigcount': 1}),
    'debrief': (('ok', 'empty'), {'img': 1, '.an': 4, '.avatar': 1, '.price': 1}),
    'debrief-tags': (('ok',), {'img': 1, '.chip': 6}),
    'debrief-done': (('ok',), {'img': 2, '.tile': 3, '.r15': 2}),
    'kho': (('ok', 'empty'), {'img': 6, '.tick': 6, '.kp': 6, '.pos': 6}),
    'kho-grid': (('ok',), {'img': 4, '.kc': 4, '.tick': 4}),
}
HEX = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![0-9a-zA-Z_-])")
HEX_PREFIX = re.compile(r'href="#i-')
URL = re.compile(r"https?://[^\s\"'<>)]+")
fails = []
rows = []


def main():
    shots = '--no-shots' not in sys.argv
    for p in list(ROOT.glob('*.html')) + [ROOT / 'm15.css']:
        t = p.read_text(encoding='utf-8')
        t2 = HEX_PREFIX.sub('', t)
        t2 = re.sub(r'href="#"', '', t2)
        m = HEX.search(t2)
        if p.name != 'index.html' and m:
            fails.append((p.name, 'hex', m.group(0)))
        if URL.search(t):
            fails.append((p.name, 'url', URL.search(t).group(0)))
    from playwright.sync_api import sync_playwright
    out = ROOT / 'shots'
    out.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for slug, (states, req) in SCREENS.items():
            for theme in ('light', 'dark'):
                for st in states:
                    if st == 'empty' and theme == 'dark':
                        continue
                    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1)
                    pg = ctx.new_page()
                    errs = []
                    pg.on('pageerror', lambda e: errs.append(str(e)))
                    reqs = []
                    pg.on('request', lambda r: reqs.append(r.url))
                    pg.goto((ROOT / (slug + '.html')).as_uri() + '?theme=%s&state=%s&lang=vi' % (theme, st))
                    pg.wait_for_timeout(300)
                    info = pg.evaluate("""()=>{const all=[...document.querySelectorAll('[data-state]')];
                      const vis=all.filter(e=>getComputedStyle(e).display!=='none');
                      const qv=[...document.querySelectorAll('[data-q=main]')].filter(e=>e.getClientRects().length>0)[0]||null;
                      const bar=document.querySelector('.actionbar');const bh=bar?bar.getBoundingClientRect().height:0;
                      const b=qv?qv.getBoundingClientRect():null;
                      return {vis:vis.length,wrong:vis.filter(e=>e.dataset.state!==%s).length,
                        qbottom:b?b.bottom:null,qtop:b?b.top:null,bar:bh,h:innerHeight,btn:document.querySelectorAll('.actionbar .btn').length,
                        tab:document.querySelectorAll('.tabbar,.fab,nav.tabs').length,sw:document.documentElement.scrollWidth,
                        miss:[...document.querySelectorAll('img')].filter(i=>!i.complete||i.naturalWidth===0).length}}""" % repr(st))
                    tag = '%s/%s/%s' % (slug, theme, st)
                    if info['wrong']:
                        fails.append((tag, 'state', 'other state visible'))
                    if info['qbottom'] is None:
                        fails.append((tag, 'q', 'no data-q=main visible'))
                    elif info['qbottom'] > info['h'] - info['bar']:
                        fails.append((tag, 'q', 'main bottom %d > %d' % (info['qbottom'], info['h'] - info['bar'])))
                    if info['btn'] > 2 or info['tab']:
                        fails.append((tag, 'bar', 'buttons %d tab %d' % (info['btn'], info['tab'])))
                    if info['sw'] > 390:
                        fails.append((tag, 'overflow', 'scrollWidth %d' % info['sw']))
                    if info['miss']:
                        fails.append((tag, 'img', '%d broken images' % info['miss']))
                    ext = [u for u in reqs if u.startswith('http')]
                    if ext:
                        fails.append((tag, 'ext', ext[0]))
                    if errs:
                        fails.append((tag, 'js', errs[0][:80]))
                    if st == 'ok' and theme == 'light':
                        for sel, n in req.items():
                            c = pg.evaluate("(s)=>document.querySelectorAll(s).length", sel)
                            if c < n:
                                fails.append((tag, 'comp', '%s %d<%d' % (sel, c, n)))
                    rows.append('%s q_bottom=%s bar=%s' % (tag, None if info['qbottom'] is None else int(info['qbottom']), int(info['bar'])))
                    if shots:
                        name = slug + ('-empty' if st == 'empty' else '') + '-' + theme + '.png'
                        pg.screenshot(path=str(out / name))
                    ctx.close()
        br.close()
    print('\n'.join(rows))
    print('FAILS: %d' % len(fails))
    for f in fails:
        print('FAIL', f)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
