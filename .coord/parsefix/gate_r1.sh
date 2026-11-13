#!/bin/bash
# PARSEFIX cong vong 1: so RID (base d117cb5 = cay BF2 sach, hai lan) + holdout + kiem du cay PF. Ket qua: run1/summary.txt
P=/d/TrueNest/TrueNestAssistant/.coord/parsefix
OUT=$P/run1; mkdir -p $OUT
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
cd $P
python diff_rid.py read D:/TrueNest/TrueNestBF2 $OUT/base_a > $OUT/read_base_a.log 2>&1
python diff_rid.py read D:/TrueNest/TrueNestBF2 $OUT/base_b > $OUT/read_base_b.log 2>&1
python diff_rid.py read D:/TrueNest/TrueNestPF $OUT/work > $OUT/read_work.log 2>&1
python diff_rid.py compare $OUT/base_a $OUT/base_b --report $OUT/determinism.txt > $OUT/determinism.log 2>&1
echo "determinism exit $?: $(tail -3 $OUT/determinism.log | tr '\n' ' ')" > $OUT/summary.txt
python diff_rid.py compare $OUT/base_a $OUT/work --report $OUT/compare.txt > $OUT/compare.log 2>&1
echo "compare exit $?" >> $OUT/summary.txt
python diff_rid.py sample $OUT/base_a $OUT/work $OUT/sample.jsonl > $OUT/sample.log 2>&1
echo "sample exit $? rows $(wc -l < $OUT/sample.jsonl)" >> $OUT/summary.txt
python score_holdout.py $OUT/work --base $OUT/base_a > $OUT/holdout.txt 2>&1
echo "holdout exit $?" >> $OUT/summary.txt
cat $OUT/holdout.txt >> $OUT/summary.txt
# kiem du
sed -e "s#OUT=/d/TrueNest/TrueNestAssistant/.coord/intake2/run\$R#OUT=$OUT/full#" -e 's#TREE=/d/TrueNest/TrueNestNAME#TREE=/d/TrueNest/TrueNestPF#' \
    -e 's#x_intake2_#x_pf_#' -e 's#D:/TrueNest/TrueNestNAME --out .coord/brokersim/out_intake2#D:/TrueNest/TrueNestPF --out .coord/brokersim/out_pf#' \
    /d/TrueNest/TrueNestAssistant/.coord/intake2/run_all.sh > $P/run_all_pf.sh
BASE=d117cb5 bash $P/run_all_pf.sh 1 > $OUT/full_all.log 2>&1
cat $OUT/full/summary.txt >> $OUT/summary.txt
cat $OUT/summary.txt
