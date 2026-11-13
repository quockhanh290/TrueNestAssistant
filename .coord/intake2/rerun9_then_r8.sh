#!/bin/bash
# Chay rieng 9 bai do cua run9 (khong song song), roi giao Codex vong 8.
D=/d/TrueNest/TrueNestAssistant/.coord/intake2
cd /d/TrueNest/TrueNestNAME
grep -E '^FAILED ' $D/run9/full_v.log | sed -E 's/^FAILED ([^ ]+).*/\1/' | sort -u > $D/run9/red_ids.txt
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 python -m pytest -q -p no:cacheprovider $(cat $D/run9/red_ids.txt) > $D/run9/rerun.log 2>&1
echo "rerun: $(tail -1 $D/run9/rerun.log)"
codex exec -s workspace-write --skip-git-repo-check - < $D/codex_prompt_r8.md > $D/codex_r8.log 2>&1
echo "codex r8 exit $?"
