"""Dump the area readers' answers for every multicity1 golden text and every RentInDanang post.
Usage (run once per checkout, in that checkout's directory):  python .coord/geoseg/golden_dump.py <out.json>
Then .coord/geoseg/golden_diff.py compares the two dumps.  Read-only on the RID database."""
import json, os, sys
HERE = os.getcwd()
sys.path.insert(0, HERE)
sys.path.insert(0, "D:/TrueNest/TrueNestGEOSEG/tests/acceptance/multicity1")
import golden_common as gc
import locations

golden = json.load(open("D:/TrueNest/TrueNestGEOSEG/tests/acceptance/multicity1/golden_multicity1.json", encoding="utf-8"))


def read(text):
    return {"listing": locations.guess_area(text), "client": locations.guess_client_area(text)}


out = {"texts": [{"text": t, **read(t)} for t in golden["texts"]], "rid": {}}
for row_id, text in gc.rid_rows():
    out["rid"][str(row_id)] = {"text": text, **read(text)}
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False)
print("texts", len(out["texts"]), "rid", len(out["rid"]))
