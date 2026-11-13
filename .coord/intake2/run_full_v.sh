#!/bin/bash
# Chay lai toan bo test INTAKE2 co ghi thu tu tung bai (de phan dinh bai do WinError 32)
OUT=/d/TrueNest/TrueNestAssistant/.coord/intake2/run9; mkdir -p $OUT
cd /d/TrueNest/TrueNestNAME
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 python -m pytest -p no:cacheprovider -n auto -v > $OUT/full_v.log 2>&1
echo "full: $(tail -1 $OUT/full_v.log)" > $OUT/summary.txt
grep -E '^(FAILED|ERROR) ' $OUT/full_v.log | cut -c1-200 >> $OUT/summary.txt
cat $OUT/summary.txt
