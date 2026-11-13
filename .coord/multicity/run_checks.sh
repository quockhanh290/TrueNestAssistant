#!/bin/bash
# Kiem doc lap Multicity ngoai sandbox. Ket qua: .coord/multicity/run1/
OUT=/d/TrueNest/TrueNestAssistant/.coord/multicity/run1; mkdir -p $OUT
T=/d/TrueNest/TrueNestCity
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
cd $T
python -m pytest -q -p no:cacheprovider tests/acceptance/multicity1/test_multicity1.py > $OUT/acc.log 2>&1
echo "acc: $(tail -1 $OUT/acc.log)" > $OUT/summary.txt
python -m pytest -q -p no:cacheprovider -n auto > $OUT/full.log 2>&1
echo "full: $(tail -1 $OUT/full.log)" >> $OUT/summary.txt
grep -E '^(FAILED|ERROR) ' $OUT/full.log | cut -c1-160 > $OUT/full_red.txt
E2E_RUN_DIR="$T/_e2e_run" python -m scripts.e2e.runner --all > $OUT/sim.log 2>&1
grep -E '^[A-Z][0-9]+ +(ĐẠT|CHƯA)' $OUT/sim.log > $OUT/sim_lines.txt
echo "sim: $(wc -l < $OUT/sim_lines.txt) lines, red $(grep -c CHƯA $OUT/sim_lines.txt)" >> $OUT/summary.txt
grep CHƯA $OUT/sim_lines.txt | cut -c1-140 >> $OUT/summary.txt
# dot bien tren ban sao
M=/c/tmp/city_mut; rm -rf $M; mkdir -p $M
git archive HEAD | tar -x -C $M
git diff HEAD > $OUT/tree.patch
(cd $M && git apply --whitespace=nowarn $OUT/tree.patch) 2>> $OUT/summary.txt
for f in $(git ls-files --others --exclude-standard -- cities.py tests/acceptance/multicity1); do mkdir -p $M/$(dirname $f); cp $f $M/$f; done
python /d/TrueNest/TrueNestAssistant/.coord/multicity/tests/run_mutations.py $M tests/acceptance/multicity1/test_multicity1.py > $OUT/mutations.log 2>&1
echo "mutations: KILLED $(grep -c KILLED $OUT/mutations.log) SURVIVED $(grep -c SURVIVED $OUT/mutations.log) NOT_APPLIED $(grep -c 'NOT APPLIED' $OUT/mutations.log)" >> $OUT/summary.txt
grep -E 'SURVIVED|NOT APPLIED' $OUT/mutations.log | cut -c1-140 >> $OUT/summary.txt
cat $OUT/summary.txt
