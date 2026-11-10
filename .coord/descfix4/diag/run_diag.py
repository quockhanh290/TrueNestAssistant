"""DESCFIX4 root-cause run: holdout-7 items, 3 runs x {known empty (as graded), known from parser (as Prod)}.
Writes every raw model feature with its own verdict (check_features on that one feature)."""
import sys, os, json
W = 'D:/TrueNest/TrueNestDESCFIX4'
sys.path.insert(0, W)
os.environ['ANTHROPIC_API_KEY'] = open('D:/TrueNest/TrueNestAssistant/anthropic_key.txt').read().strip()
ws = 'D:/TrueNest/TrueNestAssistant/anthropic_workspace.txt'
if os.path.exists(ws): os.environ['ANTHROPIC_WORKSPACE_ID'] = open(ws).read().strip()
from db import rawdesc as R
import desc_ai, parser
assert 'DESCFIX4' in R.__file__ and 'DESCFIX4' in desc_ai.__file__
H = 'D:/TrueNest/TrueNestAssistant/.coord/rawdesc/holdout-7/'
items = [json.loads(l) for l in open(H + 'items.jsonl', encoding='utf8')]
out_dir = W + '/.coord/descfix4/diag/'
total = 0.0
modes = sys.argv[1].split(',') if len(sys.argv) > 1 else ['empty', 'prod']
for mode in modes:
    for run in (1, 2, 3):
        out = open(out_dir + f'{mode}_run{run}.jsonl', 'w', encoding='utf8')
        for it in items:
            raw = it.get('raw_text') or ''
            known = {} if mode == 'empty' else R._known({'parsed': parser.parse_listing(raw)['fields']})
            source = R.filtered_source(raw)
            f = desc_ai.call_model(source, known)
            total += desc_ai.last_cost_usd()
            rows = []
            for x in (f or []):
                k, d = R.check_features([x], source=source, raw_text=raw, known=known)
                rows.append({'vi': x.get('vi') if isinstance(x, dict) else None,
                             'quote': x.get('quote') if isinstance(x, dict) else None,
                             'verdict': 'kept' if k else ','.join(d)})
            kept, drops = R.check_features(f or [], source=source, raw_text=raw, known=known)
            out.write(json.dumps({'id': it['id'], 'failed': f is None, 'known': known, 'feats': rows,
                                  'text': R.compose_description(kept), 'drops': drops},
                                 ensure_ascii=False, default=str) + '\n')
            out.flush()
        out.close()
        print(mode, run, 'done cost', round(total, 4), flush=True)
