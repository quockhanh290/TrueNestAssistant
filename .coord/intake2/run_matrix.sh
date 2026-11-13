#!/bin/bash
# Independent matrix run in the tree. Usage: run_matrix.sh <round>
R=$1; OUT=/d/TrueNest/TrueNestAssistant/.coord/intake2/run$R; mkdir -p "$OUT"
cd /d/TrueNest/TrueNestNAME/tests/acceptance/intake2 || exit 1
export LISTING_AI=0 PYTHONIOENCODING=utf-8 PYTHONUTF8=1 BOT_DB_PATH=C:/tmp/mx_$R.db MATRIX_LOG="$OUT/matrix.jsonl"
rm -f "$MATRIX_LOG"; : > "$OUT/matrix.txt"
for k in test_S0 test_S1 test_S2 test_S3 "test_T5 or test_TW or test_TP" "test_RE or test_RM or test_RN or test_RO or test_RA or test_RT or test_RP or test_RS or test_L1 or test_G5 or test_HH or test_B"; do
  python -m pytest test_intake_matrix.py -q --no-header -p no:cacheprovider --tb=no -k "Matrix and ($k)" 2>&1 | grep -E '^(FAILED|ERROR|SUBFAILED)|passed|failed' | cut -c1-150 >> "$OUT/matrix.txt"
done
echo matrix-done >> "$OUT/matrix.txt"
