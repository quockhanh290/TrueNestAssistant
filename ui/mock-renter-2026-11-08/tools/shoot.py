"""Screenshot every screen x theme x state at 390x844 (first viewport).
Usage: python tools/shoot.py [--group a|b|c|d|e|_base|all] [--id s2-detail] [--themes light,dark] [--states ok,loading,...]
Output: shots/<id>-<dir>-<theme>-<state>[-<view>].png"""
import argparse
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from mocklib import ROOT, load_screens, file_urls, directions, THEMES  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--group', default='all')
    ap.add_argument('--id')
    ap.add_argument('--themes', default=','.join(THEMES))
    ap.add_argument('--states')
    ap.add_argument('--lang', default='en')
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    out = ROOT / 'shots'
    out.mkdir(exist_ok=True)
    n = 0
    with sync_playwright() as p:
        br = p.chromium.launch()
        for s in load_screens(a.group, a.id):
            states = a.states.split(',') if a.states else s['states']
            for label, f in directions(s):
                if not (ROOT / f).exists():
                    print('MISSING', f)
                    continue
                for theme in a.themes.split(','):
                    jobs = [(st, None) for st in states] + [('ok', v) for v in s.get('views', [])]
                    for st, view in jobs:
                        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1)
                        pg = ctx.new_page()
                        pg.goto(file_urls(f, theme, st, view, a.lang))
                        pg.wait_for_timeout(250)
                        name = '%s-%s-%s-%s%s.png' % (s['id'], label, theme, st, '-' + view if view else '')
                        pg.screenshot(path=str(out / name))
                        ctx.close()
                        n += 1
        br.close()
    print('shots written:', n, '->', out)


if __name__ == '__main__':
    main()
