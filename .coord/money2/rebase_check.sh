#!/bin/bash
# Ghep MONEY2 len main moi (84bd0b7, co CB3) roi kiem lai. Ket qua: run3/summary.txt
OUT=/d/TrueNest/TrueNestAssistant/.coord/money2/run3; mkdir -p $OUT
T=/d/TrueNest/TrueNestMoney
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
cd $T
git diff > $OUT/before_rebase.patch
git stash push -q -- db feat_intake.py feat_listings.py feat_refresh.py renter_text.py tests/acceptance/money/test_money.py webapp/static/v2 || exit 1
git checkout -q --detach 84bd0b7 || exit 1
git stash pop > $OUT/pop.log 2>&1; echo "pop exit $?" > $OUT/summary.txt
git status --short | grep -E '^(UU|AA|DU|UD)' >> $OUT/summary.txt
git diff --stat | tail -1 >> $OUT/summary.txt
python -m pytest -q -p no:cacheprovider tests/acceptance/money2/test_money2.py > $OUT/acc.log 2>&1
echo "acc: $(tail -1 $OUT/acc.log)" >> $OUT/summary.txt
python -m pytest -q -p no:cacheprovider tests/acceptance/money/test_money.py > $OUT/money.log 2>&1
echo "money: $(tail -1 $OUT/money.log)" >> $OUT/summary.txt
python -m pytest -q -p no:cacheprovider -n auto > $OUT/full.log 2>&1
echo "full: $(tail -1 $OUT/full.log)" >> $OUT/summary.txt
grep -E '^(FAILED|ERROR) ' $OUT/full.log | cut -c1-180 >> $OUT/summary.txt
E2E_RUN_DIR="$T/_e2e_run" python -m scripts.e2e.runner --all > $OUT/sim.log 2>&1
grep -E '^[A-Z][0-9]+ +(ĐẠT|CHƯA)' $OUT/sim.log > $OUT/sim_lines.txt
echo "sim: $(wc -l < $OUT/sim_lines.txt) lines, red $(grep -c CHƯA $OUT/sim_lines.txt)" >> $OUT/summary.txt
grep CHƯA $OUT/sim_lines.txt | cut -c1-140 >> $OUT/summary.txt
cat $OUT/summary.txt
