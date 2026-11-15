"""Nhap tung module moi/diem vao tu cwd goc: python .coord/reorg/import_check.py (dat BOT_DB_PATH tam)."""
import importlib, json, sys, os
sys.path.insert(0, os.getcwd())
import _layout
m = json.load(open('.coord/reorg/mapping.json', encoding='utf-8'))
bad = []
names = [f for v in m['folders'].values() for f in v['files']]
for n in names + ['webapp.server', 'webapp.api', 'webapp.share']:
    try:
        importlib.import_module(n)
    except Exception as e:
        bad.append((n, repr(e)[:150]))
print('checked', len(names) + 3, 'bad', bad)
