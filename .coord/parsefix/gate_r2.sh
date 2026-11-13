#!/bin/bash
P=/d/TrueNest/TrueNestAssistant/.coord/parsefix
OUT=$P/run2; mkdir -p $OUT
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
cd $P
echo "round 2" > $OUT/summary.txt
ln -sfn $P/run1/base_a $OUT/base_a 2>/dev/null || cp -r $P/run1/base_a $OUT/base_a
python diff_rid.py read D:/TrueNest/TrueNestPF $OUT/work > $OUT/read_work.log 2>&1
python diff_rid.py compare $OUT/base_a $OUT/work --report $OUT/compare.txt > $OUT/compare.log 2>&1; CE=$?
LISTING_AI=0 python -m pytest /d/TrueNest/TrueNestPF/tests/acceptance/parsefix -q -p no:cacheprovider 2>&1 | tail -1 >> $OUT/summary.txt
echo "compare exit $CE" >> $OUT/summary.txt; grep -E "changed|unexpected|GATE|  - " $OUT/compare.txt >> $OUT/summary.txt
# kiem du
sed -e "s#OUT=/d/TrueNest/TrueNestAssistant/.coord/intake2/run\$R#OUT=$OUT/full#" -e 's#TREE=/d/TrueNest/TrueNestNAME#TREE=/d/TrueNest/TrueNestPF#' \
    -e 's#x_intake2_#x_pf_#' -e 's#D:/TrueNest/TrueNestNAME --out .coord/brokersim/out_intake2#D:/TrueNest/TrueNestPF --out .coord/brokersim/out_pf#' \
    /d/TrueNest/TrueNestAssistant/.coord/intake2/run_all.sh > $P/run_all_pf.sh
BASE=d117cb5 bash $P/run_all_pf.sh 2 > $OUT/full_all.log 2>&1
cat $OUT/full/summary.txt >> $OUT/summary.txt
cat $OUT/summary.txt
