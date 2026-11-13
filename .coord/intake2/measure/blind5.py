"""Blind set 5 scorer. One command, one run: python blind5.py
Input: measure/blind5.json, written by an agent that never saw the rules. Six keys.
Rule: cand_v6_frozen.py, sha checked. Output is also saved to blind5_v6.txt; if that file exists the script refuses to run."""
import json, sys, os, logging, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "blind5_v6.txt")
SHA = "b2a6d33c3e91"
if os.path.exists(OUT):
    sys.exit("blind5_v6.txt exists: this set has been used. A new rule needs a new blind set.")
sys.path.insert(0, r"C:\tmp\ik2"); sys.path.insert(0, HERE)
os.environ.update(LISTING_AI="0", BOT_DB_PATH=r"C:\tmp\ik2_run\m.sqlite"); os.chdir(r"C:\tmp\ik2")
sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.CRITICAL)
path = os.path.join(HERE, "cand_v6_frozen.py")
sha = hashlib.sha256(open(path, "rb").read()).hexdigest()[:12]
if sha != SHA:
    sys.exit(f"cand_v6_frozen.py changed: {sha} != {SHA}")
import cand_v6_frozen as cand
b = json.load(open(os.path.join(HERE, "blind5.json"), encoding="utf-8"))
NEED = {"renter": 30, "offer_ad": 40, "sale_tenant": 15, "one_price": 40, "multi_price": 15, "lease_transfer": 20}
lines = [f"rule sha {sha}", str({k: len(v) for k, v in b.items()})]
for k, n in NEED.items():
    items = b.get(k) or []
    if len(items) < n or len(set(items)) != len(items) or not all(isinstance(t, str) and t.strip() for t in items):
        sys.exit(f"bad set {k}: need {n} unique non-empty strings, got {len(items)} ({len(set(map(str, items)))} unique)")
if set(b) != set(NEED):
    sys.exit(f"unexpected keys: {sorted(b)}")
def score(label, items, f, want, ok):
    hit = [t for t in items if f(t)]
    off = [t for t in items if f(t) != want]
    n, h = len(items), len(hit)
    lines.append(f"{'PASS' if ok(h, n) else 'FAIL'} {label}: {h}/{n} = {100 * h / n:.1f}%")
    lines.extend("     " + t[:110].replace("\n", " / ") for t in off)
R, S = cand.looks_like_renter_request, cand.looks_like_sale
score("renter recall, need >= 70%", b["renter"], R, True, lambda h, n: h / n >= .70)
score("offer_ad taken as renter, need <= 5% (2 of 40)", b["offer_ad"], R, False, lambda h, n: h / n <= .05)
score("sale with tenant recall, need >= 75%", b["sale_tenant"], S, True, lambda h, n: h / n >= .75)
score("offer_ad taken as sale, need <= 5% (old 1 of 20)", b["offer_ad"], S, False, lambda h, n: h / n <= .05)
score("renter taken as sale, need 0", b["renter"], S, False, lambda h, n: h == 0)
score("sale_tenant taken as renter, need 0", b["sale_tenant"], R, False, lambda h, n: h == 0)
M = cand.has_several_prices
score("multi_price recall, need >= 70%", b["multi_price"], M, True, lambda h, n: h / n >= .70)
score("one_price warned, need <= 3%", b["one_price"], M, False, lambda h, n: h / n <= .03)
score("lease_transfer taken as sale, need <= 5%", b["lease_transfer"], S, False, lambda h, n: h / n <= .05)
lines.append("OVERALL " + ("FAIL" if any(l.startswith("FAIL") for l in lines) else "PASS"))
text = "\n".join(lines)
open(OUT, "w", encoding="utf-8").write(text + "\n")
print(text)
