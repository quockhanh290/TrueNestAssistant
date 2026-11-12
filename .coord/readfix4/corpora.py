"""READFIX4: load every real-post corpus available on this machine (Nhà Tốt 8.076 + RID sets)."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAIN = "D:/TrueNest/TrueNestAssistant"
SOURCES = [
    "C:/tmp/geo/audit/posts.json",                                  # Nhà Tốt 8.076
    os.path.join(ROOT, ".coord/fwdfix/sim/corpus.json"),            # RID 30 (PARSEGOLD picks)
    os.path.join(ROOT, "tests/acceptance/secfix/data/parsegold_posts.json"),  # RID 300
    os.path.join(MAIN, ".coord/parsefix/holdout/to_label.jsonl"),   # RID holdout 204
]
def load():
    out = []
    for p in SOURCES:
        if not os.path.exists(p):
            continue
        if p.endswith(".jsonl"):
            rows = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
        else:
            rows = json.load(open(p, encoding="utf-8"))
            if isinstance(rows, dict):
                rows = rows.get("cases") or rows.get("posts") or list(rows.values())
        for x in rows:
            t = x if isinstance(x, str) else (x.get("t") or x.get("text") or x.get("raw_text") or "")
            if t:
                out.append((os.path.basename(p), t))
    return out
