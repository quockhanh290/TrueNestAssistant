#!/bin/bash
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8 LISTING_AI=0
for T in /d/TrueNest/TrueNestPF /d/TrueNest/TrueNestBF2; do cd $T; echo "== $T"
python -m pytest /d/TrueNest/TrueNestAssistant/.coord/parsefix/test_parsefix_r2.py -q -p no:cacheprovider 2>&1 | grep -E "^FAILED|passed|failed" | sed 's/ - .*//' ; done
