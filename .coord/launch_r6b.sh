#allow-wait
A=/d/TrueNest/TrueNestAssistant/.coord
NOTE='\nNote: an earlier run of this same task stopped at a usage limit, so the working tree already holds part of this work, uncommitted. Read git diff first, keep what is right, and finish the rest. Do not reset or revert the tree. If your usage limit runs out, stop and say so.\n'
{ cat $A/intake2/codex_prompt_r6.md; printf "$NOTE"; } > $A/intake2/codex_prompt_r6b.md
{ cat $A/multicity/codex_prompt.md; printf "$NOTE"; } > $A/multicity/codex_prompt_r2.md
rm -f $A/intake2/r6.done $A/multicity/r1.done
(cd /d/TrueNest/TrueNestNAME && codex exec -s workspace-write --skip-git-repo-check - < $A/intake2/codex_prompt_r6b.md > $A/intake2/codex_r6b.log 2>&1; echo "r6b exit $?" > $A/intake2/r6.done) &
sleep 60
(cd /d/TrueNest/TrueNestCity && codex exec -s workspace-write --skip-git-repo-check - < $A/multicity/codex_prompt_r2.md > $A/multicity/codex_r2.log 2>&1; echo "city exit $?" > $A/multicity/r1.done) &
wait
cat $A/intake2/r6.done $A/multicity/r1.done
grep -l "hit your usage limit" $A/intake2/codex_r6b.log $A/multicity/codex_r2.log
true
