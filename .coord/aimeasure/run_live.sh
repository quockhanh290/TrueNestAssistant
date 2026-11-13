#!/bin/bash
# Live AI measurement on holdout2 (owner approved 2/11). Key read from file into env, never printed.
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
export ANTHROPIC_API_KEY="$(tr -d '\r\n' < /d/TrueNest/TrueNestAssistant/anthropic_key.txt)"
export ANTHROPIC_WORKSPACE_ID="$(tr -d '\r\n' < /d/TrueNest/TrueNestAssistant/anthropic_workspace.txt)"
A=/d/TrueNest/TrueNestAssistant/.coord/aimeasure
SET=/d/TrueNest/TrueNestAssistant/.coord/parsefix/holdout2
cd $A
python ai_holdout.py --tree D:/TrueNest/TrueNestAssistant --set $SET --mode product --runs 3 --out $A/live --yes > $A/live_product.log 2>&1
echo "product exit $?" >> $A/live_product.log
python ai_holdout.py --tree D:/TrueNest/TrueNestAssistant --set $SET --mode extended --runs 3 --out $A/live --yes > $A/live_extended.log 2>&1
echo "extended exit $?" >> $A/live_extended.log
python score.py --set $SET --runs-dir $A/live --labels $SET/labels.jsonl > $A/live_score.txt 2>&1
cat $A/live/*_usage.json >> $A/live_score.txt 2>/dev/null
