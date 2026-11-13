#!/bin/bash
# #allow-wait
A=/d/TrueNest/TrueNestAssistant/.coord/intake2
cd /d/TrueNest/TrueNestNAME && codex exec -s workspace-write --skip-git-repo-check - < $A/codex_prompt_r5b.md > $A/codex_r5b.log 2>&1
r=$?; echo "r5b exit $r"; tail -c 3500 $A/codex_r5b.log
grep -q "usage limit" <(tail -c 800 $A/codex_r5b.log) && { echo LIMIT; exit 0; }
[ $r -eq 0 ] || exit 0
bash $A/run_all.sh 5
bash $A/run_matrix.sh 5
echo checks-done
