"""Cham out_new/out_old.jsonl theo holdout.jsonl. Dung: python score.py [errs]"""
import json, os, sys, collections
here = os.path.dirname(os.path.abspath(__file__))
H = {r["id"]: r for r in map(json.loads, open(os.environ.get("HOLDOUT") or f"{here}/holdout.jsonl", encoding="utf8"))}
PRICE = (0.10, 0.50)   # USD/MTok vao, ra: ai/ai_budget.py PRICES["claude-haiku-5-5"]
FIELDS = ["max_price", "min_price", "bedrooms", "districts", "move_in", "lease_months",
          "furnishing", "pets", "property_type", "softreq_keys"]
LANGS = ["vi", "en", "ru", "zh", "ko"]
if os.environ.get("NODIST"): FIELDS.remove("districts")


def norm(f):
    o = {}
    if f.get("max_price") is not None: o["max_price"] = int(f["max_price"])
    if f.get("min_price") is not None: o["min_price"] = int(f["min_price"])
    b = f.get("bedroom_options") or ([f["bedrooms"]] if f.get("bedrooms") is not None else None)
    if b: o["bedrooms"] = sorted(set(b))
    d = [a.get("district") or a.get("name") for a in (f.get("areas") or [])] or ([f["district"]] if f.get("district") else [])
    if d: o["districts"] = sorted(set(d))
    if f.get("move_in"): o["move_in"] = str(f["move_in"])
    if f.get("lease_months"): o["lease_months"] = int(f["lease_months"])
    if f.get("furnishing"): o["furnishing"] = f["furnishing"]
    if f.get("pets") in ("allowed", "none"): o["pets"] = f["pets"] == "allowed"
    if f.get("property_type"): o["property_type"] = f["property_type"]
    if f.get("softreq_keys"): o["softreq_keys"] = list(f["softreq_keys"])
    return o


def norm_ai(a):
    """AI thuan: JSON tho cua model, chua qua _validated / luat."""
    if not isinstance(a, dict): return {}
    f = {"max_price": a.get("max_price_vnd"), "min_price": a.get("min_price_vnd"), "move_in": a.get("move_in"),
         "lease_months": a.get("lease_months"), "furnishing": a.get("furnishing"),
         "pets": a.get("pets"), "property_type": a.get("property_type"), "softreq_keys": a.get("softreq_keys")}
    f = {k: v for k, v in f.items() if v not in (None, "", [])}
    for k in ("max_price", "min_price", "lease_months"):
        if k in f and not isinstance(f[k], (int, float)): f.pop(k)
    if isinstance(a.get("bedrooms"), list) and a["bedrooms"]:
        f["bedroom_options"] = [x for x in a["bedrooms"] if isinstance(x, int)]
    if isinstance(a.get("districts"), list) and a["districts"]:
        f["areas"] = [{"district": x} for x in a["districts"] if isinstance(x, str)]
    return norm(f)


def expect_norm(h):
    return {k.replace("_vnd", ""): v for k, v in h["expect"].items()}


def amb_norm(h):
    out = set()
    for a in h["ambiguous"]:
        k = a.split("(")[0]
        out.add("max_price" if k == "price" else k.replace("_vnd", ""))
    return out


def judge(field, exp, got):
    if field == "move_in": return str(got).startswith(exp)
    if field in ("bedrooms", "districts"): return got == sorted(set(exp))
    return got == exp


def score(recs, view):
    T = {(f, l): [0, 0] for f in FIELDS for l in LANGS}
    fp = collections.Counter(); sk = collections.Counter(); skl = {l: [0, 0] for l in LANGS}
    errs = []
    for r in recs:
        h = H[r["id"]]; lang = h["lang"]
        got = norm(r["final"]) if view == "final" else norm_ai(r.get("ai_raw"))
        exp = expect_norm(h); amb = amb_norm(h)
        for f in FIELDS:
            if f == "softreq_keys":
                e = set(exp.get(f, [])); g = set(got.get(f, []))
                skl[lang][0] += len(e & g); skl[lang][1] += len(e)
                bad = g - e - amb
                sk["tp"] += len(e & g); sk["fn"] += len(e - g); sk["fpcode"] += len(bad)
                if bad: fp[f] += 1
                if (e - g) or bad: errs.append((r["id"], f, sorted(e), sorted(g)))
            elif f in exp:
                T[(f, lang)][1] += 1
                if f in got and judge(f, exp[f], got[f]): T[(f, lang)][0] += 1
                else: errs.append((r["id"], f, exp[f], got.get(f)))
            elif f in got and f not in amb:
                fp[f] += 1; errs.append((r["id"], f + "(FP)", None, got[f]))
    return T, fp, sk, skl, errs


def pct(v, p):
    s = sorted(v); return s[min(len(s) - 1, int(round(p * (len(s) - 1))))]


def main():
    D = {t: [json.loads(l) for l in open(f"{here}/out_{t}.jsonl", encoding="utf8")] for t in ("new", "old")}
    res = {}
    for key in [("new", "final"), ("old", "final"), ("new", "ai"), ("old", "ai")]:
        res[key] = score(D[key[0]], key[1])
        T, fp, sk, skl, errs = res[key]
        print("==", key, f"(n={len(D[key[0]])})")
        for f in FIELDS:
            if f == "softreq_keys":
                print(f"{f:14}", " ".join(f"{l}:{skl[l][0]}/{skl[l][1]}" for l in LANGS),
                      f"ALL:{sk['tp']}/{sk['tp']+sk['fn']} FPcau={fp[f]} FPma={sk['fpcode']}")
                continue
            print(f"{f:14}", " ".join(f"{l}:{T[(f,l)][0]}/{T[(f,l)][1]}" for l in LANGS),
                  f"ALL:{sum(T[(f,l)][0] for l in LANGS)}/{sum(T[(f,l)][1] for l in LANGS)} FP={fp[f]}")
    for t, recs in D.items():
        ok = [r for r in recs if r.get("in_tok") is not None]
        i = sum(r["in_tok"] for r in ok); o = sum(r["out_tok"] for r in ok)
        c = (i * PRICE[0] + o * PRICE[1]) / 1e6
        api = [r["api_s"] for r in ok]; tot = [r["total_s"] for r in recs]
        print(t, f"calls_ok={len(ok)}/{len(recs)} err={sum(1 for r in recs if r.get('err'))} in={i} out={o} "
              f"usd={c:.5f} per_msg={c/max(1,len(ok)):.6f} api p50={pct(api,.5):.2f} p95={pct(api,.95):.2f} "
              f"max={max(api):.2f} | total p50={pct(tot,.5):.2f} p95={pct(tot,.95):.2f}")
    if len(sys.argv) > 1:
        for e in res[("new", "final")][4]: print(e)


main()
