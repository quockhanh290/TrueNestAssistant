#!/bin/bash
# Ghep INTAKE2 (vong 8) len main 3dfbf14 (CB3 + MONEY2) roi kiem du. Ket qua: run10/summary.txt
D=/d/TrueNest/TrueNestAssistant/.coord/intake2
T=/d/TrueNest/TrueNestNAME
mkdir -p $D/run10
git -C /d/TrueNest/TrueNestAssistant worktree remove --force /d/TrueNest/TrueNestTry 2>/dev/null
cd $T
git diff HEAD --binary > $D/r8_before_rebase.patch
git stash push -q || exit 1
git checkout -q --detach 3dfbf14 || exit 1
git stash pop > $D/run10/pop.log 2>&1; echo "pop exit $?" > $D/run10/pre.txt
git status --short | grep -E '^(UU|AA|DU|UD)' >> $D/run10/pre.txt
cat $D/run10/pre.txt
grep -q "pop exit 0" $D/run10/pre.txt || exit 1
cd $D/..
BASE=3dfbf14 bash intake2/run_all.sh 10 > intake2/run10_all.log 2>&1
bash intake2/run_matrix.sh 10 > intake2/run10_matrix.log 2>&1
cd $T
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 LISTING_AI=0 python -m pytest -q -p no:cacheprovider tests/acceptance/intake2/test_intake_matrix_taps.py tests/acceptance/intake2/test_intake_r7_extra.py tests/acceptance/intake3/test_intake3_gaps.py 2>&1 | tail -1 >> $D/run10/summary.txt
grep -E "passed|failed" $D/run10/matrix.txt | grep -oE "[0-9]+ (passed|failed|skipped|error)" | awk '{s[$2]+=$1} END{for(k in s) print "matrix", k, s[k]}' >> $D/run10/summary.txt
cat $D/run10/summary.txt
