#allow-wait
A=/d/TrueNest/TrueNestAssistant/.coord
printf '\nNote: the tree is now at main, which already fixed the tie in find_street_in_text (longest first, text order breaks ties). Any line of the task or a test comment that describes that old bug is out of date; do not re-fix it, and keep the behaviour of main in locations.py.\n' >> $A/multicity/codex_prompt.md
(cd /d/TrueNest/TrueNestNAME && codex exec -s workspace-write --skip-git-repo-check - < $A/intake2/codex_prompt_r6.md > $A/intake2/codex_r6.log 2>&1; echo "r6 exit $?" > $A/intake2/r6.done) &
sleep 60
cd /d/TrueNest/TrueNestCity && git checkout -q --detach 6066a4a
(codex exec -s workspace-write --skip-git-repo-check - < $A/multicity/codex_prompt.md > $A/multicity/codex_r1.log 2>&1; echo "city exit $?" > $A/multicity/r1.done) &
sleep 60
cd /d/TrueNest/TrueNestAssistant && git worktree add --detach /d/TrueNest/TrueNestTG 6066a4a 2>&1 | tail -1
cd /d/TrueNest/TrueNestTG && codex exec -s workspace-write --skip-git-repo-check - < $A/tglive/codex_prompt.md > $A/tglive/codex_r1.log 2>&1; echo "tg exit $?" > $A/tglive/r1.done
wait
cat $A/intake2/r6.done $A/multicity/r1.done $A/tglive/r1.done
