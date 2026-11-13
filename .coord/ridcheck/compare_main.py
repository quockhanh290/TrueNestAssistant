"""Field reading: INTAKE2 build tree (new_*) vs main cc51e76 (main_*), same rows, raw read_listing values."""
import json, glob, sys, collections as C
sys.stdout.reconfigure(encoding="utf-8")
def load(p):
    d = {}
    for f in glob.glob(p):
        for l in open(f, encoding="utf-8"):
            x = json.loads(l); d[x["id"]] = x
    return d
A, B = load("C:/tmp/ridcheck-out/new_*.jsonl"), load("C:/tmp/ridcheck-out/main_*.jsonl")
print("rows new", len(A), "main", len(B), "ids equal", set(A) == set(B))
diff = C.Counter(); ex = {}
for i in A:
    a, b = A[i]["raw_bot"], B[i]["raw_bot"]
    for k in a:
        if a[k] != b[k]:
            diff[k] += 1; ex.setdefault(k, []).append((i[-6:], b[k], a[k]))
print("raw field differs main -> new:", dict(diff), "rows with any diff:", sum(1 for i in A if A[i]["raw_bot"] != B[i]["raw_bot"]))
for k, v in ex.items(): print(" ", k, v[:5])
print("exceptions main:", C.Counter(k for r in B.values() for k in r["exc"]))
print("web_status main:", C.Counter(r["web_status"] for r in B.values()))
