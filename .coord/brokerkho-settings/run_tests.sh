#!/bin/sh
# BROKERKHO-SETTINGS: test acceptance của màn + tầng nhanh, --timeout=120. Kết quả: .coord/brokerkho-settings/tests-*.txt
cd "$(dirname "$0")/../.."
python -m pytest tests/acceptance/brokerkho tests/acceptance/kho_public tests/test_kho_i18n_keys_k1.py -q --timeout=120 -p no:cacheprovider > .coord/brokerkho-settings/tests-acceptance.txt 2>&1
echo "acceptance exit $?" >> .coord/brokerkho-settings/tests-acceptance.txt
python -m pytest $(sed 's/#.*//' .coord/test-timing-2026-11-15/fast_tier_files.txt | tr -d '\r' | grep -v '^ *$') -q --timeout=120 -p no:cacheprovider > .coord/brokerkho-settings/tests-fast.txt 2>&1
echo "fast exit $?" >> .coord/brokerkho-settings/tests-fast.txt
