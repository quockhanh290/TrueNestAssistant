export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
A=/d/TrueNest/TrueNestAssistant/.coord
cd /d/TrueNest/TrueNestBF && git checkout -- locations.py && git checkout -q --detach cc51e76
git status --short | grep -v '^warning'
python -m pytest $A/brokerfin/bf1/test_bf1.py tests/test_small2_locations.py -q -p no:cacheprovider --tb=line 2>&1 | tail -4 | cut -c1-200
python $A/brokerfin/bf1/street_seeds.py /d/TrueNest/TrueNestBF 2>&1 | tail -2
python scripts/dev/pregate.py --base cc51e76 2>&1 | grep -E '^(PASS|FAIL|SKIP) ' | cut -c1-260
echo ==== UI7
cd /d/TrueNest/TrueNestUI7 && git checkout -q --detach cc51e76
python -m pytest tests/test_uipolish7.py tests/test_detailfix.py tests/test_listing_detail_layout.py -q -p no:cacheprovider --tb=line 2>&1 | tail -4 | cut -c1-200
python scripts/dev/pregate.py --base cc51e76 2>&1 | grep -E '^(PASS|FAIL|SKIP) ' | cut -c1-260
