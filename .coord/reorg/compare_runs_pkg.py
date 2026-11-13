"""So tung tep giua ban sys.path (rb_*.json) va ban package (rp_*.json). Dung: python compare_runs_pkg.py C:/tmp"""
import glob
import json
import sys

d = sys.argv[1] if len(sys.argv) > 1 else 'C:/tmp'
a, b = {}, {}
for f in glob.glob(f'{d}/rb_*.json') + glob.glob(f'{d}/pb_*.json'):
    a.update(json.load(open(f, encoding='utf-8')))
for f in glob.glob(f'{d}/rp_*.json') + glob.glob(f'{d}/pp_*.json'):
    b.update(json.load(open(f, encoding='utf-8')))
same = diff = both_to = one_to = 0
for k in sorted(set(a) & set(b)):
    x, y = a[k], b[k]
    if x['rc'] == 'timeout' and y['rc'] == 'timeout':
        both_to += 1
    elif x['rc'] == 'timeout' or y['rc'] == 'timeout':
        one_to += 1
        print('ONE-TIMEOUT', k, '| sys.path:', x['tail'][:70], '| pkg:', y['tail'][:70])
    elif x['counts'] == y['counts'] and x['rc'] == y['rc']:
        same += 1
    else:
        diff += 1
        print('DIFF', k, '| sys.path:', x['tail'][:90], '| pkg:', y['tail'][:90])
print('sys.path', len(a), 'pkg', len(b), '| khop', same, 'lech', diff, 'qua-han-ca-hai', both_to, 'qua-han-mot-ben', one_to)
print('tep do o ca hai (khop)', sum(1 for k in set(a) & set(b) if a[k]['rc'] not in (0, 'timeout') and a[k]['counts'] == b[k]['counts']))
