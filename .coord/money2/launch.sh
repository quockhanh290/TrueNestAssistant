#!/bin/bash
# Dung cay MONEY2 tu main 8eebc1d, chay test chap nhan tren ban goc, roi giao Codex.
C=/d/TrueNest/TrueNestAssistant/.coord/money2
T=/d/TrueNest/TrueNestMoney
cd /d/TrueNest/TrueNestAssistant
[ -d $T ] || git worktree add --detach $T 8eebc1d
cd $T && git checkout -q --detach 8eebc1d
ls renter_text.py db/money.py webapp/static/v2/forms.js || exit 1
mkdir -p tests/acceptance/money2
cp $C/test_money2.py $C/post_path_baseline.json tests/acceptance/money2/
PYTHONIOENCODING=utf-8 PYTHONUTF8=1 python -m pytest -q -p no:cacheprovider tests/acceptance/money2/test_money2.py > $C/base_run.log 2>&1
echo "base: $(tail -1 $C/base_run.log)"
codex exec -s workspace-write --skip-git-repo-check - < $C/codex_prompt.md > $C/codex.log 2>&1
echo "codex exit $?"
