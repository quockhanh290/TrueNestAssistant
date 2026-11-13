#!/bin/bash
# Kiem doc lap MONEY2 ngoai sandbox. Ket qua: .coord/money2/run1/summary.txt
OUT=/d/TrueNest/TrueNestAssistant/.coord/money2/run1; mkdir -p $OUT
T=/d/TrueNest/TrueNestMoney
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
cd $T
python -m pytest -q -p no:cacheprovider tests/acceptance/money2/test_money2.py > $OUT/acc.log 2>&1
echo "acc: $(tail -1 $OUT/acc.log)" > $OUT/summary.txt
grep -E '^(FAILED|ERROR) ' $OUT/acc.log | cut -c1-180 >> $OUT/summary.txt
python -m pytest -q -p no:cacheprovider -n auto > $OUT/full.log 2>&1
echo "full: $(tail -1 $OUT/full.log)" >> $OUT/summary.txt
grep -E '^(FAILED|ERROR) ' $OUT/full.log | cut -c1-180 >> $OUT/summary.txt
E2E_RUN_DIR="$T/_e2e_run" python -m scripts.e2e.runner --all > $OUT/sim.log 2>&1
grep -E '^[A-Z][0-9]+ +(ĐẠT|CHƯA)' $OUT/sim.log > $OUT/sim_lines.txt
echo "sim: $(wc -l < $OUT/sim_lines.txt) lines, red $(grep -c CHƯA $OUT/sim_lines.txt)" >> $OUT/summary.txt
grep CHƯA $OUT/sim_lines.txt | cut -c1-140 >> $OUT/summary.txt
cat $OUT/summary.txt
