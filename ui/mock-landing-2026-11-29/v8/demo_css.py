"""Tach phan CSS cua demo chat (khung may .phone/.dm, man app .scr) tu CSS trang v5, bo moi luat cua trang v5
(.hero, .w, h1, body...) vi v8 co lop cung ten. Giu @keyframes ma luat demo dung, giu @media neu ben trong co luat demo."""
import re

KEEP = re.compile(r'(\.dm\b|\.dm-|\.scr\b|\.phone\b|\.sc\b|\.tall\b)')


def blocks(css):
    """tach cac khoi cap ngoai: (prelude, body) - body la noi dung giua { } (da can ngoac)"""
    i, n, out = 0, len(css), []
    while i < n:
        j = css.find('{', i)
        if j < 0: break
        pre = css[i:j]
        d, k = 1, j + 1
        while k < n and d:
            if css[k] == '{': d += 1
            elif css[k] == '}': d -= 1
            k += 1
        out.append((re.sub(r'/\*.*?\*/', '', pre, flags=re.S).strip(), css[j + 1:k - 1]))
        i = k
    return out


def extract(css):
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    keep, names = [], set()
    for pre, body in blocks(css):
        if pre.startswith('@font-face') or pre.startswith('@keyframes'): continue
        if pre.startswith('@media') or pre.startswith('@supports'):
            inner = extract(body)
            if inner.strip(): keep.append('%s{%s}' % (pre, inner))
            continue
        if KEEP.search(pre):
            keep.append('%s{%s}' % (pre, body))
    s = '\n'.join(keep)
    used = set(re.findall(r'animation(?:-name)?\s*:\s*([\w-]+)', s))
    for pre, body in blocks(css):
        m = re.match(r'@keyframes\s+([\w-]+)', pre)
        if m and m.group(1) in used: s += '\n%s{%s}' % (pre, body)
    return s
