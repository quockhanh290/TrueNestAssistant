#!/bin/bash
# usage: run_one.sh <tag> <mode args...>   (concurrent_updates 256, cây 2b8, watchdog)
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8 MB_CONCURRENT=256 MB_TREE='C:\tmp\mbtree-2b8'
OUT=/c/tmp/multibroker/v5; tag=$1; shift
export MB_WD_OUT="C:/tmp/multibroker/v5/wd_${tag}.json" MB_TAGX="_$tag"
cd "$(dirname "$0")"
timeout 1500 python mb_harness_wd.py "$@" --out $OUT/${tag}.json > $OUT/${tag}.log 2>&1
echo DONE $tag $? >> $OUT/done.txt
