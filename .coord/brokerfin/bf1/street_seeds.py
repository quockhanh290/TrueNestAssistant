"""Measure find_street_in_text across PYTHONHASHSEED values.

Usage: python street_seeds.py <tree_root> [--limit N]
Reads D:/RentInDanang/rental-leads/rental.db read-only (full_text of every row).
Prints per-pair differences, union of differing rows, and the rows with a result.
Exit 0 when the three seeds agree on every row, 1 otherwise.
"""
import json, os, subprocess, sys, sqlite3

DB = "D:/RentInDanang/rental-leads/rental.db"
SEEDS = (1, 2, 3)

CHILD = r'''
import sys, json
sys.path.insert(0, sys.argv[1])
import locations
texts = json.load(open(sys.argv[2], encoding="utf-8"))
out = [locations.find_street_in_text(t) for t in texts]
json.dump(out, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False)
'''


def run(root, texts_path, tmp, seed):
    outp = os.path.join(tmp, f"out_{seed}.json")
    env = dict(os.environ, PYTHONHASHSEED=str(seed), PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-c", CHILD, root, texts_path, outp],
                       env=env, cwd=root, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"seed {seed} failed:\n{r.stderr[-800:]}")
    return json.load(open(outp, encoding="utf-8"))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    root = os.path.abspath(sys.argv[1])
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = [r[0] or "" for r in con.execute("select full_text from listings order by id")]
    con.close()
    if limit:
        rows = rows[:limit]
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        tp = os.path.join(tmp, "texts.json")
        json.dump(rows, open(tp, "w", encoding="utf-8"), ensure_ascii=False)
        res = {s: run(root, tp, tmp, s) for s in SEEDS}
    n = len(rows)
    diff_any = set()
    print(f"tree={root} rows={n}")
    for a, b in ((1, 2), (1, 3), (2, 3)):
        d = {i for i in range(n) if res[a][i] != res[b][i]}
        diff_any |= d
        print(f"seed {a} vs {b}: {len(d)} differ")
    print(f"union differing rows: {len(diff_any)} ({100*len(diff_any)/n:.2f}%)")
    print(f"rows with a result (seed 1): {sum(1 for x in res[1] if x)}")
    for i in sorted(diff_any)[:3]:
        print("  example row", i, [res[s][i] for s in SEEDS])
    sys.exit(1 if diff_any else 0)


if __name__ == "__main__":
    main()
