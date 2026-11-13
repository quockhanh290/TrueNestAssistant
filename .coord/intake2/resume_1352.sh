#!/bin/bash
# Chờ hạn mức Codex mở lại rồi chạy nối tiếp vòng 4 và nhãn /s/. #allow-wait
A=/d/TrueNest/TrueNestAssistant/.coord
sleep $(( $(date -d '2026-11-01 13:52' +%s) - $(date +%s) ))
cd /d/TrueNest/TrueNestNAME && codex exec -s workspace-write --skip-git-repo-check - < $A/intake2/codex_prompt_r4b.md > $A/intake2/codex_r4c.log 2>&1
r=$?; echo "r4 exit $r"; tail -c 1500 $A/intake2/codex_r4c.log
[ $r -eq 0 ] || exit 0
sleep 5
cd /d/TrueNest/TrueNestLBL && codex exec -s workspace-write --skip-git-repo-check - < $A/sharelabel/codex_prompt_b.md > $A/sharelabel/codex_c.log 2>&1
echo "label exit $?"; tail -c 1500 $A/sharelabel/codex_c.log
