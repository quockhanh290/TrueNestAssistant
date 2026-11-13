"""Check each RID text in test_parsefix.py is in the corpus and outside the holdout. Prints lines, no holdout row."""
import ast
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import diff_rid as D  # noqa: E402

T = D.texts()
HOLD = {i for i, _ in json.load(open(os.path.join(HERE, "holdout", "holdout_ids.json"), encoding="utf-8"))["ids"]}
free = "\n".join(D.mask(t) for i, t in T.items() if i not in HOLD)
held = "\n".join(D.mask(t) for i, t in T.items() if i in HOLD)
src = open(os.path.join(HERE, "test_parsefix.py"), encoding="utf-8").read()
lines = src.splitlines()
ok, miss, inhold = 0, [], []
for n in ast.walk(ast.parse(src)):
    if not (isinstance(n, ast.Constant) and isinstance(n.value, str)):
        continue
    if n.value.isidentifier():
        continue
    tag = lines[n.end_lineno - 1]
    if "RID" not in tag or "SYN" in tag or n.value.startswith(("PARSEFIX", "RID")):
        continue
    for part in n.value.split("\n"):
        part = part.strip()
        if len(part) < 12:
            continue
        if part in free:
            ok += 1
        elif part in held:
            inhold.append(part[:80])
        else:
            miss.append(part[:80])
print("found", ok, "missing", len(miss), "holdout only", len(inhold))
for m in miss:
    print("  MISSING", m)
for m in inhold:
    print("  HOLDOUT", m)
sys.exit(1 if miss or inhold else 0)
