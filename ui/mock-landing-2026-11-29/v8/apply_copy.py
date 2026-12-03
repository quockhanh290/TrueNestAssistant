"""Ap cac muc status=applied trong copy_items.py vao nguon dung (build_v8.py, build_kh.py, build_legal.py).
Moi cap (cu, moi): cu phai xuat hien dung n lan -> thay; neu cu da het va moi da co -> bo qua (chay lai khong hong).
Khac di -> bao loi, khong ghi tep nao.  Chay: python apply_copy.py [--dry]"""
import pathlib
import sys

from copy_items import ITEMS

V8 = pathlib.Path(__file__).resolve().parent
texts, errs, done, skip = {}, [], 0, 0
for item in ITEMS:
    if item['status'] != 'applied':
        continue
    for f, old, new, n in item['src']:
        t = texts.setdefault(f, (V8 / f).read_text(encoding='utf-8'))
        c = t.count(old)
        if old in new and new in t:      # cau moi chi noi them vao cau cu, da ap roi
            skip += 1
        elif c == n:
            texts[f] = t.replace(old, new)
            done += 1
        elif c == 0 and new in t:
            skip += 1
        else:
            errs.append('%s %s: cu xuat hien %d lan (can %d): %r' % (item['id'], f, c, n, old[:90]))
if errs:
    print('\n'.join(errs))
    sys.exit(1)
if '--dry' not in sys.argv:
    for f, t in texts.items():
        (V8 / f).write_text(t, encoding='utf-8')
print('thay', done, '| da co san', skip, '| tep', sorted(texts))
