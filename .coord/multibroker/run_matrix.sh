#!/bin/bash
# Ma tran do v2 (2/11): Poisson + burst, AI off/on. Toi da 5 tien trinh cung luc vi may da ban (CPU nen ~70-80%).
# Ket qua: C:/tmp/multibroker/v2/*.json. Cu phap: run_matrix.sh [burst|poisson|sens|all]
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
cd "$(dirname "$0")"
OUT=/c/tmp/multibroker/v2; mkdir -p $OUT
run() {
  tag=$1; shift
  timeout 5400 python mb_harness.py "$@" --out $OUT/$tag.json > $OUT/$tag.log 2>&1
}
export -f run; export OUT
phase=${1:-all}
jobs=()
if [[ $phase == burst || $phase == all ]]; then
  for n in 50 20 5; do for ai in off on; do jobs+=("burst_${n}_${ai} --mode burst --n $n --ai $ai"); done; done
fi
if [[ $phase == poisson || $phase == all ]]; then
  for r in 1 0.5 0.3 0.2 0.1; do for ai in off on; do jobs+=("poisson_${r}_${ai} --mode poisson --rate $r --dur 330 --ai $ai"); done; done
fi
if [[ $phase == sens ]]; then
  for ai in off on; do jobs+=("sens200_burst_20_${ai} --mode burst --n 20 --ai $ai --delay 0.2"); jobs+=("sens200_poisson_0.3_${ai} --mode poisson --rate 0.3 --dur 330 --ai $ai --delay 0.2"); done
fi
printf '%s\n' "${jobs[@]}" | xargs -P 5 -I{} bash -c 'run {}'
echo MATRIX_DONE $phase
