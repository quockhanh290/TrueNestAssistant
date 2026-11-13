#!/bin/sh
# Red or green per test, counting a failed subtest as red. Usage: sh baseline_by_test.sh <tree> <out file>
cd "$1" || exit 1
LISTING_AI=0 BOT_DB_PATH=C:/tmp/ik2_run/base_by.sqlite PYTHONIOENCODING=utf-8 PYTHONUTF8=1 \
  python -m pytest tests/acceptance/intake2/test_intake2.py -q --tb=no -p no:cacheprovider -o addopts= --no-header -rA > "$2.raw" 2>&1
python - "$2" <<'PY'
import re, sys
out = sys.argv[1]
raw = open(out + ".raw", encoding="utf-8", errors="replace").read().splitlines()
names, red = set(), set()
for line in raw:
    m = re.match(r"^(PASSED|FAILED|ERROR|SUBFAILED|SUBFAIL|SUBPASSED|SUBPASS)\S*\s.*?::(test_\w+)", line)
    if not m:
        continue
    names.add(m.group(2))
    if m.group(1).startswith(("FAIL", "ERROR", "SUBFAIL")):
        red.add(m.group(2))
green = sorted(names - red)
with open(out, "w", encoding="utf-8") as f:
    f.write(f"tests {len(names)} red {len(red)} green {len(green)}\n")
    f.write("\n".join(green) + "\n" + (raw[-1] if raw else "") + "\n")
PY
