"""Dump what the area readers answer for every multicity1 golden text (+ RID rows), run once per checkout:
  python .coord/geolite/golden_dump.py <out.json>     (cwd = that checkout; read-only, AI off)
Then: python .coord/geolite/golden_diff.py old.json new.json .coord/geolite/golden-diff.md"""
import json
import os
import sys

HERE = os.getcwd()
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join("D:/TrueNest/TrueNestGEOLITE", "tests/acceptance/multicity1"))
import golden_common as gc  # noqa: E402
import listing_ai  # noqa: E402
import locations  # noqa: E402

listing_ai._call_model = lambda _t, **_k: None          # rule parser only: no network, deterministic
golden = json.load(open("D:/TrueNest/TrueNestGEOLITE/tests/acceptance/multicity1/golden_multicity1.json", encoding="utf-8"))


def read(text):
    fields = {}
    try:
        listing_ai._CACHE.clear()
        fields = listing_ai.read_listing(text, 0)["fields"]
    except Exception as exc:                                  # keep the dump going, record the failure
        fields = {"error": str(exc)[:80]}
    return {"area": locations.guess_area(text), "client": locations.guess_client_area(text),
            "street": locations.find_street_in_text(text), "ward": locations.find_ward(text),
            "read": {k: fields.get(k) for k in ("district", "ward", "street", "error")}}


out = {"texts": [{"text": t, **read(t)} for t in golden["texts"]], "rid": {}}
for row_id, text in gc.rid_rows():
    out["rid"][str(row_id)] = {"text": text, **read(text)}
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, default=repr)
print("texts", len(out["texts"]), "rid", len(out["rid"]))
