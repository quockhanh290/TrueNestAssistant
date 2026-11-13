#!/bin/bash
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
for T in /d/TrueNest/TrueNestPF /d/TrueNest/TrueNestBF2; do
  cd $T; echo "== $T $(git rev-parse --short HEAD)"
  python -m pytest -q -p no:cacheprovider "tests/acceptance/readerfix/test_rf_gate_r4.py::test_studio_with_one_bed_beside_a_two_bedroom_unit_leaves_bedrooms_empty" "tests/acceptance/uifix/test_uifix.py::test_swipes_untouched_below_77_or_outside_telegram" 2>&1 | tail -4
done
