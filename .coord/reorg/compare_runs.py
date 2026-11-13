import json
a = json.load(open('.coord/reorg/base_results.json', encoding='utf-8'))
b = json.load(open('.coord/reorg/after_results.json', encoding='utf-8'))
same = diff = 0
print('base', len(a), 'after', len(b))
for k in sorted(set(a) & set(b)):
    x, y = a[k], b[k]
    if x['rc'] == 'timeout' and y['rc'] == 'timeout':
        same += 1
        continue
    if x['counts'] == y['counts'] and x['rc'] == y['rc']:
        same += 1
    else:
        diff += 1
        print('DIFF', k, '| base:', x['tail'][:90], '| after:', y['tail'][:90])
print('same', same, 'diff', diff, 'both-timeout', sum(1 for k in set(a) & set(b) if a[k]['rc'] == 'timeout' and b[k]['rc'] == 'timeout'))
print('base fail files', sum(1 for v in a.values() if v['rc'] != 0), 'after fail files', sum(1 for v in b.values() if v['rc'] != 0))
