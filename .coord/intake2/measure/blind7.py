"""Blind set 7 scorer. One command, one run: python blind7.py
Input: measure/blind7.json, written by an agent that never saw the rules. Seven keys.
Rule: cand_v8_frozen.py (v6 with the EITHER pattern only, third pass: price between the two offers), sha checked. Nine checks and thresholds as blind set 5, plus
two for both_ways, fixed before the set existed. Sale is scored as it ships: the rule plus the FWDFIX exception in
is_rental_relevant (rent price with bedrooms and no billion stays a rental); the bare rule is printed beside it.
Output is saved to blind7_v8.txt; if that file exists the script refuses to run."""
import json, sys, os, re, logging, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "blind7_v8.txt")
SHA = "09b4c151620c"
if os.path.exists(OUT):
    sys.exit("blind7_v8.txt exists: this set has been used. A new rule needs a new blind set.")
TREE = r"D:\TrueNest\TrueNestAssistant"
sys.path.insert(0, TREE); sys.path.insert(0, HERE)
os.makedirs(r"C:\tmp\ik2_run", exist_ok=True)
os.environ.update(LISTING_AI="0", BOT_DB_PATH=r"C:\tmp\ik2_run\m7.sqlite"); os.chdir(TREE)
sys.stdout.reconfigure(encoding="utf-8"); logging.disable(logging.CRITICAL)
path = os.path.join(HERE, "cand_v8_frozen.py")
sha = hashlib.sha256(open(path, "rb").read()).hexdigest()[:12]
if sha != SHA:
    sys.exit(f"cand_v8_frozen.py changed: {sha} != {SHA}")
import cand_v8_frozen as cand
lp = cand.lp
b = json.load(open(os.path.join(HERE, "blind7.json"), encoding="utf-8"))
NEED = {"renter": 30, "offer_ad": 40, "sale_tenant": 15, "one_price": 40, "multi_price": 15, "lease_transfer": 20, "both_ways": 20}
lines = [f"rule sha {sha}", str({k: len(v) for k, v in b.items()})]
for k, n in NEED.items():
    items = b.get(k) or []
    if len(items) < n or len(set(items)) != len(items) or not all(isinstance(t, str) and t.strip() for t in items):
        sys.exit(f"bad set {k}: need {n} unique non-empty strings, got {len(items)} ({len(set(map(str, items)))} unique)")
if set(b) != set(NEED):
    sys.exit(f"unexpected keys: {sorted(b)}")
BED = re.compile(r"\d+\s*[- ]?\s*(?:pn|phong ngu|bed(?:room)?)\b")
def shipped_sale(t):
    f = lp._strip_accents(lp._norm(lp._ascii_digits(t)))
    return cand.looks_like_sale(t) and not (lp._rental_price_evidence(f) and BED.search(f) and not lp._SALE_BILLION.search(f))
def score(label, items, f, want, ok):
    hit = [t for t in items if f(t)]
    off = [t for t in items if bool(f(t)) != want]
    n, h = len(items), len(hit)
    lines.append(f"{'PASS' if ok(h, n) else 'FAIL'} {label}: {h}/{n} = {100 * h / n:.1f}%")
    lines.extend("     " + t[:110].replace("\n", " / ") for t in off)
R, S, B = cand.looks_like_renter_request, shipped_sale, cand.looks_like_sale
score("renter recall, need >= 70%", b["renter"], R, True, lambda h, n: h / n >= .70)
score("offer_ad taken as renter, need <= 5%", b["offer_ad"], R, False, lambda h, n: h / n <= .05)
score("sale with tenant recall, need >= 75%", b["sale_tenant"], S, True, lambda h, n: h / n >= .75)
score("offer_ad taken as sale, need <= 5%", b["offer_ad"], S, False, lambda h, n: h / n <= .05)
score("renter taken as sale, need 0", b["renter"], S, False, lambda h, n: h == 0)
score("sale_tenant taken as renter, need 0", b["sale_tenant"], R, False, lambda h, n: h == 0)
M = cand.has_several_prices
score("multi_price recall, need >= 70%", b["multi_price"], M, True, lambda h, n: h / n >= .70)
score("one_price warned, need <= 3%", b["one_price"], M, False, lambda h, n: h / n <= .03)
score("lease_transfer taken as sale, need <= 5%", b["lease_transfer"], S, False, lambda h, n: h / n <= .05)
score("both_ways taken as sale, need <= 5%", b["both_ways"], S, False, lambda h, n: h / n <= .05)
score("both_ways taken as renter, need <= 5%", b["both_ways"], R, False, lambda h, n: h / n <= .05)
lines.append("OVERALL " + ("FAIL" if any(l.startswith("FAIL") for l in lines) else "PASS"))
for k, label in (("sale_tenant", "sale_tenant"), ("offer_ad", "offer_ad"), ("both_ways", "both_ways")):
    lines.append(f"info bare rule, no exception, {label}: {sum(bool(B(t)) for t in b[k])}/{len(b[k])}")
text = "\n".join(lines)
open(OUT, "w", encoding="utf-8").write(text + "\n")
print(text)
