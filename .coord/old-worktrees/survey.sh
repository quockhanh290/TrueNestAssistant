#!/bin/bash
# Do tung worktree: commit, so tep sua chua commit, so tep chua track (bo pycache/_e2e_run/node_modules),
# lan sua moi nhat (gio may), dung luong MB. Chi doc. Ket qua: survey.tsv
OUT=/d/TrueNest/TrueNestAssistant/.coord/old-worktrees/survey.tsv
echo -e "path\thead\tbranch\tmodified\tuntracked\tlast_mtime\tmb" > $OUT
git -C /d/TrueNest/TrueNestAssistant worktree list --porcelain | awk '/^worktree /{p=substr($0,10)} /^HEAD /{h=substr($2,1,7)} /^branch /{b=$2} /^detached/{b="-"} /^$/{print p"\t"h"\t"b; b=""}' | while IFS=$'\t' read p h b; do
  [ -d "$p" ] || { echo -e "$p\t$h\t$b\tMISSING\t\t\t" >> $OUT; continue; }
  m=$(git -C "$p" status --porcelain --untracked-files=no 2>/dev/null | wc -l)
  u=$(git -C "$p" status --porcelain --untracked-files=all 2>/dev/null | grep '^??' | grep -v -E '__pycache__|_e2e_run|node_modules|\.pytest_cache|debug\.log' | wc -l)
  t=$(find "$p" -type f -not -path '*/.git/*' -not -path '*/__pycache__/*' -newermt '2000-01-01' -printf '%TY-%Tm-%Td %TH:%TM\n' 2>/dev/null | sort | tail -1)
  s=$(du -sm "$p" 2>/dev/null | cut -f1)
  echo -e "$p\t$h\t$b\t$m\t$u\t$t\t$s" >> $OUT
done
# thu muc TrueNest* khong phai worktree
for d in /d/TrueNest/TrueNest*/; do d=${d%/}; grep -q "^$d	" $OUT || grep -qi "^${d/\/d\//D:/}	" $OUT || echo -e "$d\tNOT_WORKTREE\t\t\t\t\t$(du -sm "$d" | cut -f1)" >> $OUT; done
df -h /d | tail -1 >> $OUT
echo done
