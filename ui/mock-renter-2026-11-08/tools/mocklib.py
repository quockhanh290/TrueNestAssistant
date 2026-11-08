"""Shared helpers for shoot.py / check.py. ASCII output only (Windows console)."""
import json
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
THEMES = ['light', 'dark']

EXAMPLE = dict(
    id='base-example', group='_base', title='Base example', two_directions=False, files=['_base/example.html'],
    states=['ok', 'loading', 'empty', 'error', 'expired'], views=[], has_bar=True,
    q=dict(selector='[data-q=main]'),
    required=[dict(sel=s, min=n) for s, n in [
        ('.hero img', 1), ('.price', 1), ('.spec-grid .spec', 4), ('.chips .chip', 3), ('.mapcard img', 1), ('.lrow', 3),
        ('.group .grow', 2), ('.slot', 3), ('.avatar', 1), ('.actionbar .btn', 1), ('.callout', 1)]])


def load_screens(group=None, sid=None):
    if group == '_base':
        return [EXAMPLE]
    data = json.loads((ROOT / 'screens.json').read_text(encoding='utf-8'))
    out = []
    for s in data['screens']:
        if group and group != 'all' and s['group'] != group:
            continue
        if sid and s['id'] != sid:
            continue
        out.append(s)
    return out


def file_urls(rel, theme, state, view=None, lang='en'):
    q = 'theme=%s&state=%s&lang=%s' % (theme, state, lang)
    if view:
        q += '&view=' + view
    return (ROOT / rel).as_uri() + '?' + q


def directions(screen):
    """yield (dir_label, relative_file)."""
    for f in screen['files']:
        stem = os.path.basename(f)[:-5]
        label = stem.rsplit('-', 1)[-1] if stem.endswith(('-A', '-B')) else 'A'
        yield label, f


def text_files():
    skip_dirs = {'shots', 'tools', '__pycache__'}
    for p in ROOT.rglob('*'):
        if not p.is_file():
            continue
        if any(part in skip_dirs for part in p.relative_to(ROOT).parts):
            continue
        if p.suffix.lower() in ('.html', '.css', '.js', '.json', '.svg'):
            yield p
