import json, glob, sys, collections
cases = [json.loads(l)['id'] for l in open('D:/TrueNest/_security_holdout6/cases_ai.jsonl', encoding='utf-8')]
d = sys.argv[1]
runs = {}
for n in '123':
    r = {}
    for p in glob.glob(f'{d}/_part_run{n}_*.jsonl'):
        for l in open(p, encoding='utf-8'):
            x = json.loads(l)
            if x.get('loi') and x['id'] in r: continue
            r[x['id']] = x
    runs[n] = r
ok = lambda x: bool(x) and not x.get('loi') and all(v is not False for v in x.get('keys', {}).values())
g = collections.Counter(); t = collections.Counter(); miss = []; fail = collections.defaultdict(list)
for i in cases:
    k = i[3]; t[k] += 1
    rs = [runs[n].get(i) for n in '123']
    if any(r is None for r in rs): miss.append(i)
    if all(ok(r) for r in rs): g[k] += 1
    else: fail[k].append(i + ('' if not any(ok(r) for r in rs) else '~'))
print('3/3:', sum(g.values()), '/', len(cases), ' '.join(f'{k}:{g[k]}/{t[k]}' for k in sorted(t)))
print('thieu:', miss)
for k in sorted(fail): print(k, 'khong_dat:', len(fail[k]), 'dao_dong:', sum(1 for x in fail[k] if x.endswith('~')))
