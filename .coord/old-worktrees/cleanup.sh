#!/bin/bash
# Chu du an duyet 2/11: sao luu roi xoa worktree cu. Moi cay: diff.patch + tep chua track -> BK/<ten>,
# kiem so tep khop roi moi git worktree remove --force. Lech thi BO QUA cay do va ghi lai.
S=/d/TrueNest/TrueNestAssistant/.coord/old-worktrees/survey.tsv
BK=/d/TrueNest/_wt_backups-2026-11-02; mkdir -p $BK
LOG=/d/TrueNest/TrueNestAssistant/.coord/old-worktrees/cleanup.log; : > $LOG
KEEP='^D:/TrueNest/(TrueNestAssistant|TrueNestProd|TrueNestNAME|TrueNestMoney|TrueNestCB1|TrueNestLBL|TrueNestUI6|TrueNestSMALL)$'
DONE='^D:/TrueNest/(TrueNestCity|TrueNestM0211|TrueNestMNY|TrueNestUI7|TrueNestBF|TrueNestBASE)$'
awk -F'\t' 'NR>1 && $7~/^[0-9]+$/ {print $1"\t"$6}' $S | while IFS=$'\t' read p t; do
  [[ "$p" == D:/TrueNest/* ]] || continue
  [[ "$p" =~ $KEEP ]] && continue
  if [[ ! "$p" =~ $DONE ]] && [[ ! "$t" < "2026-10-31" ]]; then echo "SKIP_RECENT $p $t" >> $LOG; continue; fi
  name=$(echo "${p#D:/TrueNest/}" | tr '/' '_'); d=$BK/$name; mkdir -p $d/untracked
  git -C "$p" rev-parse HEAD > $d/head.txt
  git -C "$p" diff HEAD --binary > $d/diff.patch
  mod=$(git -C "$p" status --porcelain --untracked-files=no | wc -l)
  inpatch=$(git -C "$p" diff HEAD --name-only | wc -l)
  git -C "$p" status --porcelain --untracked-files=all | grep '^??' | cut -c4- | sed 's/^"//;s/"$//' \
    | grep -v -E '__pycache__|_e2e_run|node_modules|\.pytest_cache' > $d/untracked.txt
  want=$(wc -l < $d/untracked.txt)
  (cd "$p" && while IFS= read -r f; do [ -f "$f" ] && cp --parents "$f" $d/untracked/; done < $d/untracked.txt)
  got=$(find $d/untracked -type f | wc -l)
  if [ "$mod" != "$inpatch" ] || [ "$want" != "$got" ]; then echo "MISMATCH $p mod=$mod patch=$inpatch untr=$want copied=$got" >> $LOG; continue; fi
  if git -C /d/TrueNest/TrueNestAssistant worktree remove --force "$p" 2>>$LOG; then echo "REMOVED $p mod=$mod untr=$got" >> $LOG
  else echo "REMOVE_FAIL $p" >> $LOG; fi
done
git -C /d/TrueNest/TrueNestAssistant worktree prune
echo "removed $(grep -c ^REMOVED $LOG) mismatch $(grep -c ^MISMATCH $LOG) fail $(grep -c ^REMOVE_FAIL $LOG) skip $(grep -c ^SKIP_RECENT $LOG)"
du -sm $BK | cut -f1
