#!/bin/bash
# AIFIELDS gate part 1: live AI on holdout3, work tree and main, 3 runs each (owner approved AI measuring 2/11).
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
export ANTHROPIC_API_KEY="$(tr -d '\r\n' < /d/TrueNest/TrueNestAssistant/anthropic_key.txt)"
export ANTHROPIC_WORKSPACE_ID="$(tr -d '\r\n' < /d/TrueNest/TrueNestAssistant/anthropic_workspace.txt)"
M=/d/TrueNest/TrueNestAssistant/.coord/aimeasure
O=/d/TrueNest/TrueNestAssistant/.coord/aifields
SET=/d/TrueNest/TrueNestAssistant/.coord/parsefix/holdout3
cd $M
python ai_holdout.py --tree D:/TrueNest/TrueNestAIF --set $SET --mode product --runs 3 --out $O/live_aif --yes > $O/live_aif.log 2>&1
echo "aif exit $?" >> $O/live_aif.log
python ai_holdout.py --tree D:/TrueNest/TrueNestBF2 --set $SET --mode product --runs 3 --out $O/live_main --yes > $O/live_main.log 2>&1
echo "main exit $?" >> $O/live_main.log
{ echo "== work (AIF)"; python score.py --set $SET --runs-dir $O/live_aif --labels $SET/labels.jsonl; cat $O/live_aif/*_usage.json
  echo; echo "== main d117cb5"; python score.py --set $SET --runs-dir $O/live_main --labels $SET/labels.jsonl; cat $O/live_main/*_usage.json; } > $O/live_score.txt 2>&1
