"""Cong RENTERINTAKEA: chay bo giu rieng qua read_demand_ex (AI that + fill_missing_from_rules).
Dung: python gate.py <repo> <new|old>   -> out_<tag>.jsonl cung thu muc. Khong ghi DB (ai_budget/ai_health bi vo hieu)."""
import datetime as dt, json, os, sys, time, urllib.request
repo, tag = os.path.abspath(sys.argv[1]), sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
os.chdir(repo); sys.path.insert(0, repo)
if not os.environ.get("ANTHROPIC_API_KEY"):          # cung nguon start-all.ps1: anthropic_key.txt o goc main
    for p in (r"D:\TrueNest\TrueNestAssistant\anthropic_key.txt", os.path.join(repo, "anthropic_key.txt")):
        if os.path.exists(p):
            os.environ["ANTHROPIC_API_KEY"] = open(p, encoding="utf8").read().strip(); break
    for p in (r"D:\TrueNest\TrueNestAssistant\anthropic_workspace.txt",):
        if os.path.exists(p) and not os.environ.get("ANTHROPIC_WORKSPACE_ID"):
            os.environ["ANTHROPIC_WORKSPACE_ID"] = open(p, encoding="utf8").read().strip()
assert os.environ.get("ANTHROPIC_API_KEY"), "thieu ANTHROPIC_API_KEY"
from ai import ai_budget, ai_health, demand_ai
ai_budget.reserve = lambda *a, **k: object(); ai_budget.settle = lambda *a, **k: None
ai_health.ok = lambda *a, **k: None; ai_health.failed = lambda *a, **k: None
cap = {}
_real = urllib.request.urlopen
class _R:
    def __init__(s, body): s.b = body
    def read(s): return s.b
    def __enter__(s): return s
    def __exit__(s, *a): return False
def _wrap(req, timeout=None):
    t = time.monotonic()
    try:
        with _real(req, timeout=timeout) as r: body = r.read()
    except Exception as e:
        cap["err"] = repr(e)[:200]; cap["api_s"] = time.monotonic() - t; raise
    cap["api_s"] = time.monotonic() - t; cap["body"] = body
    return _R(body)
urllib.request.urlopen = _wrap
NOW = dt.datetime(2026, 12, 3, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
rows = [json.loads(l) for l in open(os.environ.get("GATE_HOLDOUT") or os.path.join(here, "holdout.jsonl"), encoding="utf8")]
IDS = os.environ.get("GATE_IDS"); rows = [r for r in rows if not IDS or r["id"] in IDS.split(",")]
out = open(os.path.join(here, f"{os.environ.get('GATE_OUT') or 'out'}_{tag}{'_re' if IDS else ''}.jsonl"), "w", encoding="utf8")
for r in rows:
    cap.clear(); t = time.monotonic()
    res = demand_ai.read_demand_ex(r["text"], NOW)
    tries = 1
    while cap.get("err") and tries < 4 and os.environ.get("GATE_RETRY"):   # chi thu lai khi loi mang
        tries += 1; cap.clear(); time.sleep(2); res = demand_ai.read_demand_ex(r["text"], NOW)
    total = time.monotonic() - t
    rec = {"id": r["id"], "lang": r["lang"], "final": res["parsed"], "off_topic": res["off_topic"],
           "total_s": round(total, 3), "api_s": round(cap.get("api_s", 0), 3), "err": cap.get("err"), "tries": tries}
    if "body" in cap:
        d = json.loads(cap["body"]); u = d.get("usage") or {}
        rec["in_tok"], rec["out_tok"] = u.get("input_tokens"), u.get("output_tokens")
        txt = next((p.get("text") for p in d.get("content", []) if p.get("type") == "text"), "") or ""
        rec["raw_text"] = txt
        try: rec["ai_raw"] = json.loads(txt[txt.find("{"):txt.rfind("}") + 1])
        except Exception: rec["ai_raw"] = None
    out.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n"); out.flush()
print("xong", tag, len(rows))
