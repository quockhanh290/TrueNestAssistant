"""Cong chat luong AI doc nhu cau (demand_ai.read_demand). Viet 30/10/2026, CHUA chay voi AI that.

Chay that : python demand_ai_gate.py --tree D:\\TrueNest\\TrueNestCB1 --gold demand_gold.json --price-in 1.0 --price-out 5.0
Chay thu  : python demand_ai_gate.py --dry [--dry-faults 0|1] [--dry-fail-all]   (bo doc gia, khong goi mang)

Nguong dat truoc: moi tieng (vi/en/ru/zh/ko) >= 90% dung o MOI truong (max_price, bedroom_options, areas)
va 0 gia tri tu bia (dap an null ma AI tra gia tri). Neu qua --max-fail-rate so cau AI loi/lui ve luat
thi KHONG DO DUOC (khong bao DAT, khong bao so 0). Gia token (USD / 1 trieu token) lay tu dong lenh.
Khong goi mang that khi khong co ANTHROPIC_API_KEY. Khong doc broker_bot.db.
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

FIELDS = ("max_price", "bedroom_options", "areas")
LANGS = ("vi", "en", "ru", "zh", "ko")
THRESHOLD = 0.90
VN = ZoneInfo("Asia/Ho_Chi_Minh")


# ---------------------------------------------------------------- HTTP recorder
class _Resp:
    def __init__(self, raw):
        self._raw = raw

    def read(self, *_a):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


class Recorder:
    """Wraps urllib.request.urlopen: records, per read_demand call, what the HTTP layer did."""

    def __init__(self, base):
        self.base = base
        self.calls = []                 # one dict per urlopen call in the current row

    def __call__(self, req, *a, **k):
        rec = {"status": "exc", "in": 0, "out": 0, "json_ok": False, "any_field": False}
        self.calls.append(rec)
        try:
            resp = self.base(req, *a, **k)
            with resp as r:
                raw = r.read()
        except Exception as exc:        # noqa: BLE001 - recorded, then re-raised for the product to handle
            rec["error"] = type(exc).__name__
            raise
        rec["status"] = "ok"
        try:
            data = json.loads(raw.decode("utf-8"))
            usage = data.get("usage") or {}
            rec["in"], rec["out"] = int(usage.get("input_tokens") or 0), int(usage.get("output_tokens") or 0)
            text = next((p.get("text") for p in data.get("content", []) if p.get("type") == "text"), "") or ""
            s, e = text.find("{"), text.rfind("}")
            obj = json.loads(text[s:e + 1]) if 0 <= s < e else None
            if isinstance(obj, dict):
                rec["json_ok"] = True
                rec["any_field"] = any(obj.get(k) not in (None, [], "") for k in
                                       ("max_price_vnd", "bedrooms", "districts", "move_in"))
        except Exception:               # noqa: BLE001 - unparsable usage/body only changes the classification
            pass
        return _Resp(raw)


# ---------------------------------------------------------------- comparison
def _norm_bed(v):
    if v is None:
        return None
    out = set()
    for x in v:
        if isinstance(x, str):
            x = {"studio": 0, "4+": 4}.get(x.lower(), x)
        try:
            out.add(int(x))
        except (TypeError, ValueError):
            out.add(str(x))
    return out or None


def _norm_areas(v):
    if not v:
        return None
    out = set()
    for a in v:
        out.add(a.get("district") if isinstance(a, dict) else str(a))
    return out or None


def _norm_price(v):
    try:
        return None if v in (None, "") else float(v)
    except (TypeError, ValueError):
        return "bad"


def compare(row, got):
    """Returns {field: (correct, invented)}. invented = gold is null but the reader returned a value."""
    res = {}
    gp, rp = _norm_price(row.get("max_price")), _norm_price(got.get("max_price"))
    tol = float(row.get("max_price_tolerance") or 0)
    if gp is None:
        ok = rp is None
    else:
        ok = rp not in (None, "bad") and abs(rp - gp) <= tol * gp
    res["max_price"] = (ok, gp is None and rp is not None)
    gb, rb = _norm_bed(row.get("bedroom_options")), _norm_bed(got.get("bedroom_options"))
    res["bedroom_options"] = (gb == rb, gb is None and rb is not None)
    ga, ra = _norm_areas(row.get("areas")), _norm_areas(got.get("areas"))
    res["areas"] = (ga == ra, ga is None and ra is not None)
    return res


def classify(calls):
    """How this row was read: ai (a usable AI answer came back), or one of the fallback causes."""
    if not calls:
        return "no_call"                 # no key / AI off: the product went straight to the rules
    last = calls[-1]
    if last["status"] != "ok":
        return "http_error"
    if not last["json_ok"]:
        return "unparsable"
    if not last["any_field"]:
        return "ai_empty"                # answered, but nothing usable: the product falls back to the rules
    return "ai"


# ---------------------------------------------------------------- dry-run fake reader
class DryWorld:
    """A fake reader for --dry. It talks through urllib.request.urlopen (so the recorder runs) with a fake base."""

    def __init__(self, gold, faults, fail_all):
        self.gold = {r["text"]: r for r in gold}
        self.faults, self.fail_all = faults, fail_all
        self.cur = None

    def base(self, req, timeout=None, **_k):
        row = self.cur
        if self.fail_all:
            raise urllib.error.URLError("dry: network down")
        i = int(row["id"][2:])
        mp = row.get("max_price")
        bd = row.get("bedroom_options")
        ds = [a["district"] for a in row["areas"]] if row.get("areas") else None
        if self.faults:
            if row["lang"] == "ko" and i in (1, 3, 9):       # three wrong prices in ko -> ko price accuracy < 90%
                mp = (mp or 5_000_000) + 3_000_000
            if row["lang"] == "ru" and i in (7, 9):          # invented values on "no housing" sentences
                mp, bd, ds = 10_000_000, [1], ["Hải Châu"]
            if row["lang"] == "zh" and i == 5:               # an answer with no usable field
                mp = bd = ds = None
            if row["lang"] == "en" and i == 6:               # a broken answer
                raw = {"content": [{"type": "text", "text": "I cannot help"}], "usage": {"input_tokens": 400, "output_tokens": 6}}
                return _Resp(json.dumps(raw).encode())
        body = {"max_price_vnd": mp, "bedrooms": bd, "districts": ds, "move_in": None}
        raw = {"content": [{"type": "text", "text": json.dumps(body, ensure_ascii=False)}],
               "usage": {"input_tokens": 380 + len(row["text"]), "output_tokens": 40}}
        return _Resp(json.dumps(raw, ensure_ascii=False).encode("utf-8"))

    def read_demand(self, text, now):
        row = self.gold[text]
        self.cur = row
        req = urllib.request.Request("https://dry.invalid/v1/messages", data=b"{}", method="POST")
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                data = json.loads(r.read().decode("utf-8"))
            obj = json.loads(data["content"][0]["text"][data["content"][0]["text"].find("{"):])
        except Exception:                # noqa: BLE001 - the fake "falls back to rules": the dry rules read nothing
            return {}
        out = {}
        if obj.get("max_price_vnd"):
            out["max_price"] = obj["max_price_vnd"]
        if obj.get("bedrooms"):
            out["bedroom_options"] = obj["bedrooms"]
            out["bedrooms"] = min(obj["bedrooms"])
        if obj.get("districts"):
            out["areas"] = [{"name": d, "district": d, "ward": None} for d in obj["districts"]]
            out["district"] = obj["districts"][0]
        return out


# ---------------------------------------------------------------- main
def pct(n, d):
    return "n/a" if not d else "%.0f%%" % (100.0 * n / d)


def run(args):
    gold = json.load(open(args.gold, encoding="utf-8"))["rows"]
    if args.dry:
        world = DryWorld(gold, faults=args.dry_faults, fail_all=args.dry_fail_all)
        reader = world.read_demand
        rec = Recorder(world.base)
        urllib.request.urlopen = rec     # the fake reader calls urlopen through the module attribute
    else:
        if not args.tree or not os.path.exists(os.path.join(args.tree, "demand_ai.py")):
            print("KHONG DO DUOC: --tree phai tro toi cay co demand_ai.py (chua co: lane CB1 chua xong).")
            return 2
        if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
            print("KHONG DO DUOC: khong co ANTHROPIC_API_KEY, bo doc se lui ve luat o moi cau va so do khong noi gi ve AI.")
            return 2
        sys.path.insert(0, args.tree)
        os.chdir(args.tree)
        import demand_ai                  # noqa: PLC0415 - imported only after --tree is on the path
        reader = demand_ai.read_demand
        rec = Recorder(urllib.request.urlopen)
        urllib.request.urlopen = rec

    now = dt.datetime(2026, 11, 3, 10, 0, tzinfo=VN)
    stats = {l: {f: [0, 0] for f in FIELDS} for l in LANGS}          # field -> [correct, total]
    stats_sure = {l: {f: [0, 0] for f in FIELDS} for l in LANGS}
    invented = {l: [] for l in LANGS}
    how = {l: {} for l in LANGS}
    tok = {l: [0, 0, 0] for l in LANGS}                              # in, out, calls
    percall = []
    crashed = []
    for row in gold:
        l = row["lang"]
        rec.calls.clear()
        try:
            got = reader(row["text"], now) or {}
        except Exception as exc:         # noqa: BLE001 - a crash is a result, never a silent skip
            got = {}
            crashed.append((row["id"], type(exc).__name__))
        kind = classify(rec.calls)
        if kind == "ai_empty" and all(row.get(f) is None for f in FIELDS):
            kind = "ai"                  # an empty answer to a sentence with nothing to read is the right answer
        how[l][kind] = how[l].get(kind, 0) + 1
        ti, to = sum(c["in"] for c in rec.calls), sum(c["out"] for c in rec.calls)
        tok[l][0] += ti
        tok[l][1] += to
        tok[l][2] += len(rec.calls)
        percall.append((row["id"], ti, to))
        for f, (ok, inv) in compare(row, got).items():
            if not ok:
                print("SAI %s %s: AI=%s dap an=%s | %s" % (row["id"], f, got.get(f), row.get(f), row["text"]))
            for tab in ([stats, stats_sure] if not row.get("unsure") else [stats]):
                tab[l][f][1] += 1
                tab[l][f][0] += 1 if ok else 0
            if inv:
                invented[l].append((row["id"], f))

    total = len(gold)
    fb_kinds = ("no_call", "http_error", "unparsable", "ai_empty")
    fb = sum(n for l in LANGS for k, n in how[l].items() if k in fb_kinds)
    hard_fail = sum(n for l in LANGS for k, n in how[l].items() if k in ("no_call", "http_error", "unparsable")) + len(crashed)

    print("=== Cong chat luong AI doc nhu cau (%s) ===" % ("DRY - bo doc gia" if args.dry else "AI that"))
    print("%d cau; nguong: moi tieng >= %d%% moi truong va 0 gia tri tu bia\n" % (total, THRESHOLD * 100))
    print("%-4s %6s %6s %6s | %6s %6s %6s | %s" % ("", "gia", "phong", "khu", "gia*", "phong*", "khu*", "tu bia / lui ve luat"))
    for l in LANGS:
        a = stats[l]
        b = stats_sure[l]
        extra = "bia=%d lui=%s" % (len(invented[l]), ",".join("%s:%d" % (k, n) for k, n in sorted(how[l].items()) if k != "ai") or "0")
        print("%-4s %6s %6s %6s | %6s %6s %6s | %s" % (
            l, *(pct(*a[f]) for f in FIELDS), *(pct(*b[f]) for f in FIELDS), extra))
    print("(cot co dau * = chi tinh cau da chac dap an; nguong ap dung cho cot khong dau *, tinh ca cau chua chac)")
    for l in LANGS:
        for rid, f in invented[l]:
            print("  tu bia: %s truong %s" % (rid, f))
    for rid, name in crashed:
        print("  bo doc nem loi: %s %s" % (rid, name))

    print("\nCa loi / lui ve luat: %d/%d cau (trong do loi mang/JSON hong/khong goi = %d)" % (fb, total, hard_fail))
    ti = sum(tok[l][0] for l in LANGS)
    to = sum(tok[l][1] for l in LANGS)
    calls = sum(tok[l][2] for l in LANGS)
    print("Token: %d vao + %d ra qua %d lan goi (%.0f vao + %.0f ra moi cau)" % (ti, to, calls, ti / total, to / total))
    if args.price_in is None or args.price_out is None:
        print("Chi phi: khong tinh (chua cho --price-in / --price-out, USD moi 1 trieu token)")
    else:
        cost = (ti * args.price_in + to * args.price_out) / 1e6
        print("Chi phi: %.4f USD cho %d cau = %.5f USD/cau (gia vao %s, ra %s USD/1M token tu dong lenh)"
              % (cost, total, cost / total, args.price_in, args.price_out))
    worst = sorted(percall, key=lambda x: -(x[1] + x[2]))[:3]
    print("Cau ton token nhat: " + "; ".join("%s %d+%d" % w for w in worst))

    print()
    if hard_fail / total > args.max_fail_rate or fb / total > max(args.max_fail_rate, 0.30):
        print("KET LUAN: KHONG DO DUOC - %d/%d cau AI loi hoac khong dung duoc (tran %.0f%%). "
              "Khong ket luan DAT hay TRUOT; sua duong goi AI roi chay lai." % (fb, total, args.max_fail_rate * 100))
        return 2
    bad = []
    for l in LANGS:
        for f in FIELDS:
            c, t = stats[l][f]
            if t == 0 or c / t < THRESHOLD:
                bad.append("%s/%s %s" % (l, f, pct(c, t)))
        if invented[l]:
            bad.append("%s tu bia %d" % (l, len(invented[l])))
    if bad:
        print("KET LUAN: TRUOT - " + "; ".join(bad))
        return 1
    print("KET LUAN: DAT - moi tieng >= 90%% moi truong, 0 gia tri tu bia (%d cau, %d cau dap an chua chac da tinh vao)."
          % (total, sum(1 for r in gold if r.get("unsure"))))
    return 0


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", help="duong dan cay co demand_ai.py")
    ap.add_argument("--gold", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "demand_gold.json"))
    ap.add_argument("--price-in", type=float, help="USD moi 1 trieu token vao")
    ap.add_argument("--price-out", type=float, help="USD moi 1 trieu token ra")
    ap.add_argument("--max-fail-rate", type=float, default=0.20, help="ti le cau AI loi cung (mang/JSON/khong goi) toi da")
    ap.add_argument("--dry", action="store_true", help="bo doc gia, khong mang, khong can --tree")
    ap.add_argument("--dry-faults", type=int, default=1, help="1: gai loi co chu y (ra TRUOT); 0: doc dung het")
    ap.add_argument("--dry-fail-all", action="store_true", help="--dry nhung moi lan goi AI deu loi")
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
