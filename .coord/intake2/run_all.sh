#!/bin/bash
# Full checks outside the Codex sandbox. Usage: bash run_all.sh <round>
# Sim count regex: ^[A-Z][0-9]+ +(ĐẠT|CHƯA), CHƯA ĐẠT is red. No BOT_DB_PATH for the runner, no LISTING_AI=0 for pytest.
R=${1:-1}
OUT=/d/TrueNest/TrueNestAssistant/.coord/intake2/run$R
TREE=/d/TrueNest/TrueNestNAME
mkdir -p "$OUT"
cd "$TREE" || exit 1
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8

python -m pytest -q -p no:cacheprovider -n auto --junitxml=C:/tmp/x_intake2_$R.xml > "$OUT/full.log" 2>&1
echo "full exit $?" > "$OUT/summary.txt"
tail -1 "$OUT/full.log" | cut -c1-160 >> "$OUT/summary.txt"
grep -E '^(FAILED|ERROR) ' "$OUT/full.log" | cut -c1-150 > "$OUT/full_red.txt"
echo "full red lines $(wc -l < "$OUT/full_red.txt")" >> "$OUT/summary.txt"

E2E_RUN_DIR="$TREE/_e2e_run" python -m scripts.e2e.runner --all > "$OUT/sim.log" 2>&1
echo "sim exit $?" >> "$OUT/summary.txt"
grep -E '^[A-Z][0-9]+ +(ĐẠT|CHƯA)' "$OUT/sim.log" > "$OUT/sim_lines.txt"
echo "sim lines $(wc -l < "$OUT/sim_lines.txt") ok $(grep -cE '^[A-Z][0-9]+ +ĐẠT' "$OUT/sim_lines.txt") red $(grep -cE '^[A-Z][0-9]+ +CHƯA' "$OUT/sim_lines.txt")" >> "$OUT/summary.txt"
grep -E '^[A-Z][0-9]+ +CHƯA' "$OUT/sim_lines.txt" | cut -c1-140 >> "$OUT/summary.txt"

python scripts/dev/pregate.py --base ${BASE:-30cbdaa} > "$OUT/pregate.log" 2>&1
echo "pregate exit $?" >> "$OUT/summary.txt"
grep -cE '\bPASS\b' "$OUT/pregate.log" | sed 's/^/pregate PASS lines /' >> "$OUT/summary.txt"
grep -E '\bFAIL\b' "$OUT/pregate.log" | cut -c1-160 | head -20 >> "$OUT/summary.txt"

cd /d/TrueNest/TrueNestAssistant
python .coord/brokersim/run.py D:/TrueNest/TrueNestNAME --out .coord/brokersim/out_intake2 > "$OUT/brokersim.log" 2>&1
echo "brokersim exit $?" >> "$OUT/summary.txt"
echo finished >> "$OUT/summary.txt"
