"""STREETGATE: rule parser on the 158 RID posts that do not write the district, flag OFF vs ON.
Run from the repo root:  python .coord/streetgate-2026-11-29/measure.py
Answer = district stored in the RID fixture (scripts/e2e/fixtures/rid_texts.json) = the parsed.district of the
listing in broker_bot.db. Of the 158 posts, 58 had that field FILLED AT RANDOM by the e2e filler
(.coord/ridseed/m300.json filled_random.district), so their answer is not a truth; reported apart."""
import json, os, sys, collections
sys.path.insert(0, os.getcwd())
from scripts.e2e import rid_data
from intake import parser as P
from geo import locations as L

SEED = os.environ.get("RID_SEED", r"D:\TrueNest\TrueNestAssistant\.coord\ridseed\m300.json")
fr = {it["rid"]: it for it in json.load(open(SEED, encoding="utf-8"))["items"]}
fold = lambda s: P._strip_accents(L._norm(s or ""))
rows = []
for i, x in enumerate(rid_data.items()):
    lab = x["district"]
    if not lab or fold(lab) in fold(x["text"]):
        continue
    rnd = "district" in (fr.get(x["rid"], {}).get("filled_random") or {})
    res = {}
    for flag in ("0", "1"):
        os.environ["RULE_LEARNED_STREETS"] = flag
        f = P._parse_listing_uncached(x["text"], 1)["fields"]
        res[flag] = (f.get("district"), f.get("street"), f.get("ward"))
    rows.append(dict(i=i, lab=lab, rnd=rnd, off=res["0"][0], on=res["1"][0], street=res["1"][1],
                     ward=res["1"][2], text=x["text"]))


def cls(g, lab):
    return "thieu" if not g else ("dung" if g == lab else "sai")


def table(sel, name):
    c = collections.Counter()
    for r in sel:
        c[("off", cls(r["off"], r["lab"]))] += 1
        c[("on", cls(r["on"], r["lab"]))] += 1
    print(f"{name:34s} n={len(sel):3d}  TRUOC dung/sai/thieu = {c[('off','dung')]}/{c[('off','sai')]}/{c[('off','thieu')]}"
          f"   SAU = {c[('on','dung')]}/{c[('on','sai')]}/{c[('on','thieu')]}")


table(rows, "158 tin (ca nhan ngau nhien)")
table([r for r in rows if not r["rnd"]], "100 tin nhan that (khong random)")
table([r for r in rows if r["rnd"]], "58 tin nhan DIEN NGAU NHIEN")
print("--- tin doi ket qua")
for r in rows:
    if r["off"] != r["on"]:
        print(f"#{r['i']} nhan={r['lab']} random={r['rnd']} truoc={r['off']} sau={r['on']} street={r['street']} "
              f"ward={r['ward']} | {cls(r['off'], r['lab'])}->{cls(r['on'], r['lab'])}")
        print("   ", r["text"][:300].replace("\n", " / "))
json.dump(rows, open(os.path.join(os.path.dirname(__file__), "result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
