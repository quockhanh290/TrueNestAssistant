"""holdout-7 items with fake phones/handles (same method as descfix2/holdout5_items.jsonl), blind numbers n=1..60."""
import json, random, re, sys
sys.path.insert(0, 'D:/TrueNest/TrueNestDESCFIX4')
from db import rawdesc as R
H = 'D:/TrueNest/TrueNestAssistant/.coord/rawdesc/holdout-7/'
key = json.load(open(H + 'key.json', encoding='utf8'))
items = {json.loads(l)['id']: json.loads(l) for l in open(H + 'items.jsonl', encoding='utf8')}
rng = random.Random(20261109)
def fake_phone(m):
    s, out, k = m.group(0), [], 0
    for ch in s:
        if ch.isdigit():
            k += 1
            out.append(ch if k <= 3 else str(rng.randrange(10)))
        else: out.append(ch)
    return ''.join(out)
def fake_word(w):
    return ''.join((chr(rng.randrange(26) + (65 if c.isupper() else 97)) if c.isalpha() else c) for c in w)
rows = []
for n in sorted(key, key=int):
    it = items[key[n]['id']]; raw = it['raw_text']
    phone = bool(R._PHONE_RUN.search(raw))
    new = R._PHONE_RUN.sub(fake_phone, raw)
    new = re.sub(r'(@|t\.me/)(\w+)', lambda m: m.group(1) + fake_word(m.group(2)), new)
    assert R.has_source({'raw_text': new}) == R.has_source(it)
    assert len(R.filtered_source(new)) == len(R.filtered_source(raw)), n
    rows.append({'n': int(n), 'id': it['id'], 'raw_text': new, 'has_phone': phone})
with open('D:/TrueNest/TrueNestDESCFIX4/tests/acceptance/descfix4/holdout7_items.jsonl', 'w', encoding='utf8') as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
print(len(rows), sum(r['has_phone'] for r in rows))
