"""Table evidence for the streets whose district changed to a value different from the stored answer."""
import json, os, sys
sys.path.insert(0, os.getcwd())
from geo import locations as L
rows = json.load(open(os.path.join(os.path.dirname(__file__), "result.json"), encoding="utf-8"))
for r in rows:
    if r["off"] != r["on"] and r["on"] != r["lab"]:
        key = L._strip_road_prefix(L._norm(r["street"]))
        if key.startswith("duong "):
            key = key[6:]
        print("#%d answer=%s random=%s street=%s -> %s" % (r["i"], r["lab"], r["rnd"], r["street"], r["on"]))
        print("   learned:", L._learned_table().get(key))
        print("   segments:", L.street_segments(key))
        print("   counts:", L._street_evidence()[0].get(key), "conflict:", key in L._street_evidence()[1])
        print("   catalog street_districts:", L._load()["street_districts"].get(key))
