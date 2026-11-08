"""Gate checks for the renter mock. Exit code 1 if anything fails.
Usage: python tools/check.py [--group a|b|c|d|e|_base|all] [--id s2-detail] [--no-browser]
 (a) no hex colours outside _base/tokens.css   (b) every state present + exactly that state visible
 (c) [data-q=main] fully inside first viewport above the action bar (ok, 390x844, light+dark)
 (d) required component counts at state=ok   (e) no external URLs (text scan + request log)
 (f) no Google key (AIza)   (g) <=2 buttons in a single .actionbar, no tab bar/FAB, en/vi pairs balanced."""
import argparse
import re
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from mocklib import ROOT, load_screens, file_urls, directions, text_files  # noqa: E402

HEX = re.compile(r"(?<!href=\")(?<!href=')(?<!url\()#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![0-9a-zA-Z_-])")
URL = re.compile(r"https?://[^\s\"'<>)\\]+")
OKURL = ('http://www.w3.org/2000/svg',)
fails = []
rows = []

JS_STATE = """(st)=>{const all=[...document.querySelectorAll('[data-state]')];
  const vis=all.filter(e=>getComputedStyle(e).display!=='none');
  return {has:all.some(e=>e.dataset.state===st),vis:vis.length,wrong:vis.filter(e=>e.dataset.state!==st).length}}"""
JS_MAIN = """(q)=>{const e=document.querySelector(q);if(!e)return null;
  const bar=document.querySelector('.actionbar');
  const bh=bar&&getComputedStyle(bar).display!=='none'?bar.getBoundingClientRect().height:0;
  const b=e.getBoundingClientRect();return {top:b.top,bottom:b.bottom,bar:bh,h:window.innerHeight}}"""
JS_GEN = """()=>({bars:document.querySelectorAll('.actionbar').length,btn:document.querySelectorAll('.actionbar .btn').length,
  tab:document.querySelectorAll('.tabbar,.fab,nav.tabs').length,
  en:document.querySelectorAll('[data-en]').length,vi:document.querySelectorAll('[data-vi]').length})"""


def fail(scope, check, msg):
    fails.append((scope, check, msg))


def text_checks(scope_files):
    for p in text_files():
        rel = p.relative_to(ROOT).as_posix()
        if scope_files is not None and not (rel.startswith('_base/') or rel in scope_files or any(rel.startswith(d) for d in scope_files)):
            continue
        t = p.read_text(encoding='utf-8', errors='replace')
        if rel != '_base/tokens.css':
            m = HEX.search(t)
            if m:
                fail(rel, 'a-hex', m.group(0))
        for m in URL.finditer(t):
            if m.group(0) not in OKURL:
                fail(rel, 'e-url', m.group(0)[:60])
                break
        if 'AIza' in t:
            fail(rel, 'f-key', 'AIza')


def browser_checks(screens):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch()
        for s in screens:
            for label, f in directions(s):
                scope = '%s-%s' % (s['id'], label)
                if not (ROOT / f).exists():
                    fail(scope, 'file', 'missing ' + f)
                    continue
                reqs = []
                for theme in ('light', 'dark'):
                    ctx = br.new_context(viewport={'width': 390, 'height': 844})
                    pg = ctx.new_page()
                    pg.on('request', lambda r: reqs.append(r.url))
                    errs = []
                    pg.on('pageerror', lambda e: errs.append(str(e)[:80]))
                    for st in s['states']:
                        pg.goto(file_urls(f, theme, st))
                        pg.wait_for_timeout(120)
                        info = pg.evaluate(JS_STATE, st)
                        if not info['has']:
                            fail(scope, 'b-state', 'no [data-state=%s] (%s)' % (st, theme))
                        elif info['vis'] < 1:
                            fail(scope, 'b-state', 'state=%s shows nothing (%s)' % (st, theme))
                        elif info['wrong']:
                            fail(scope, 'b-state', 'state=%s shows other states (%s)' % (st, theme))
                    pg.goto(file_urls(f, theme, 'ok'))
                    pg.wait_for_timeout(200)
                    q = s['q']['selector']
                    r = pg.evaluate(JS_MAIN, q)
                    if not r:
                        fail(scope, 'c-main', 'no ' + q + ' at state=ok (%s)' % theme)
                    elif r['bottom'] > r['h'] - r['bar'] + 0.5 or r['top'] < 0:
                        fail(scope, 'c-main', '%s bottom=%d limit=%d (%s)' % (q, r['bottom'], r['h'] - r['bar'], theme))
                    if theme == 'light':
                        for c in s['required']:
                            n = pg.evaluate('(sel)=>document.querySelectorAll(sel).length', c['sel'])
                            rows.append((scope, c['sel'], n, c['min']))
                            if n < c['min']:
                                fail(scope, 'd-comp', '%s %d<%d' % (c['sel'], n, c['min']))
                        g = pg.evaluate(JS_GEN)
                        if g['bars'] > 1 or g['btn'] > 2:
                            fail(scope, 'g-bar', 'bars=%d buttons=%d' % (g['bars'], g['btn']))
                        if g['tab']:
                            fail(scope, 'g-tab', 'tab bar/FAB found')
                        if g['en'] != g['vi']:
                            fail(scope, 'g-lang', 'data-en=%d data-vi=%d' % (g['en'], g['vi']))
                    if errs:
                        fail(scope, 'js-error', errs[0])
                    ctx.close()
                for u in set(reqs):
                    if not u.startswith(('file:', 'data:')):
                        fail(scope, 'e-url', 'request ' + u[:60])
        br.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--group', default='all')
    ap.add_argument('--id')
    ap.add_argument('--no-browser', action='store_true')
    a = ap.parse_args()
    screens = load_screens(a.group, a.id)
    files = set()
    for s in screens:
        files.update(s['files'])
    if a.group == 'all' and not a.id:
        scope = None
    elif a.group == '_base':
        scope = set()
    else:
        scope = files | {a.group + '/'}
    text_checks(scope)
    if not a.no_browser:
        browser_checks(screens)
    ok_rows = sum(1 for r in rows if r[2] >= r[3])
    print('screens=%d files=%d components_ok=%d/%d' % (len(screens), len(files), ok_rows, len(rows)))
    if fails:
        for sc, ch, m in fails[:60]:
            print('FAIL %-22s %-8s %s' % (sc, ch, m))
        print('RESULT: FAIL (%d)' % len(fails))
        sys.exit(1)
    print('RESULT: PASS')


if __name__ == '__main__':
    main()
