#!/bin/bash
# Sau khi sua duong dan test_money: chay lai test_money, en2 paste box, money2, va sim.
OUT=/d/TrueNest/TrueNestAssistant/.coord/money2/run2; mkdir -p $OUT
T=/d/TrueNest/TrueNestMoney
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
cd $T
for f in tests/acceptance/money/test_money.py tests/acceptance/reader_en2/test_en2_paste_box.py tests/acceptance/money2/test_money2.py; do
  python -m pytest -q -p no:cacheprovider $f > $OUT/$(basename $f .py).log 2>&1
  echo "$f: $(tail -1 $OUT/$(basename $f .py).log)" >> $OUT/summary.txt
  grep -E '^(FAILED|ERROR) ' $OUT/$(basename $f .py).log | cut -c1-200 >> $OUT/summary.txt
done
E2E_RUN_DIR="$T/_e2e_run" python -m scripts.e2e.runner --all > $OUT/sim.log 2>&1
grep -E '^[A-Z][0-9]+ +(ĐẠT|CHƯA)' $OUT/sim.log > $OUT/sim_lines.txt
echo "sim: $(wc -l < $OUT/sim_lines.txt) lines, red $(grep -c CHƯA $OUT/sim_lines.txt)" >> $OUT/summary.txt
grep CHƯA $OUT/sim_lines.txt | cut -c1-140 >> $OUT/summary.txt
cat $OUT/summary.txt
