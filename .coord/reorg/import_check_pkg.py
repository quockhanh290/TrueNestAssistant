"""Nhap tung module theo ten package moi. Dung (tai goc repo, BOT_DB_PATH LUON la tep tam):
  python .coord/reorg/import_check_pkg.py all     # 1 tien trinh nhap het
  python .coord/reorg/import_check_pkg.py each    # moi module 1 tien trinh moi (bat loi import vong theo thu tu)
Khong sua sys.path ngoai viec dung goc repo (cwd) nhu khi chay `python -m`.
"""
import importlib
import json
import os
import subprocess
import sys
import tempfile

if 'BOT_DB_PATH' not in os.environ:
    os.environ['BOT_DB_PATH'] = os.path.join(tempfile.mkdtemp(prefix='impchk_'), 'x.db')
sys.path.insert(0, os.getcwd())
m = json.load(open('.coord/reorg/mapping.json', encoding='utf-8'))
names = [f'{k}.{f}' for k, v in m['folders'].items() for f in v['files']]
extra = ['bot', 'renter_bot', 'graceful_stop', 'webapp.server', 'webapp.api', 'webapp.share']
mode = sys.argv[1] if len(sys.argv) > 1 else 'all'
if mode == 'one':
    importlib.import_module(sys.argv[2])
    sys.exit(0)
bad = []
if mode == 'all':
    for n in names + extra:
        try:
            importlib.import_module(n)
        except Exception as e:
            bad.append((n, repr(e)[:200]))
else:
    for n in names + extra:
        r = subprocess.run([sys.executable, '.coord/reorg/import_check_pkg.py', 'one', n], capture_output=True, text=True, env=os.environ)
        if r.returncode:
            bad.append((n, (r.stderr.strip().splitlines() or ['?'])[-1][:200]))
print(mode, 'checked', len(names) + len(extra), 'bad', len(bad))
for b in bad:
    print(' ', b)
