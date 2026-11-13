#allow-wait
# Chờ tới 01:46 giờ máy (Calgary) rồi giao tiếp Multicity cho Codex.
A=/d/TrueNest/TrueNestAssistant/.coord
target=$(date -d "01:46" +%s); now=$(date +%s)
[ $target -gt $now ] && sleep $((target - now))
NOTE='\nNote: two earlier runs of this task stopped at a usage limit. The tree already holds the code and the last run was in the R26 per-file checks. Read git diff first, keep what is right, finish what is missing, then run the required checks and report. Do not reset or revert the tree. If your usage limit runs out, stop and say so.\n'
{ cat $A/multicity/codex_prompt.md; printf "$NOTE"; } > $A/multicity/codex_prompt_r3.md
rm -f $A/multicity/r1.done
cd /d/TrueNest/TrueNestCity && codex exec -s workspace-write --skip-git-repo-check - < $A/multicity/codex_prompt_r3.md > $A/multicity/codex_r3.log 2>&1
echo "city r3 exit $?" | tee $A/multicity/r1.done
grep -c "hit your usage limit" $A/multicity/codex_r3.log
true
