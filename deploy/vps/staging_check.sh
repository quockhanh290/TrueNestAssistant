#!/bin/bash
# Kiem mot moi truong sau deploy. Goi tu deploy-staging.ps1 / deploy-prod.ps1 qua "ssh ... bash -s <mode> [env]" (doc tu stdin).
#   mark  : ghi so dong hien co cua tung log vao /tmp/truenest-<env>-mark (TRUOC deploy)
#   check : in trang thai 4 unit, health, va so dong loi CHI trong phan log ghi them sau mark
#   env   : staging (mac dinh) | prod  (PRODPREP 05/12)
# Khong in noi dung env/token.
E=${2:-staging}
case "$E" in
  staging) PORT=18081 ;;
  prod) PORT=18080 ;;
  *) echo "env khong ho tro: $E"; exit 2 ;;
esac
L=/var/lib/truenest/$E/logs
M=/tmp/truenest-$E-mark
LOGS="bot.log renter_bot.log webapp.log"
case "$1" in
  mark)
    : > "$M"
    for f in $LOGS; do echo "$f $(wc -l < "$L/$f" 2>/dev/null || echo 0)" >> "$M"; done
    ;;
  check)
    # 03/12: staging dung duong ham co ten (quick tunnel truenest-tunnel-staging da tat)
    for u in truenest-web@$E truenest-bot@$E truenest-renter@$E truenest-tunnel-named-$E; do
      printf '    %-30s %s\n' "$u" "$(systemctl is-active "$u")"
    done
    printf '    %-30s %s\n' health "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:$PORT/api/health)"
    bad=0
    for f in $LOGS; do
      n0=$(awk -v f="$f" '$1==f{print $2}' "$M" 2>/dev/null); n0=${n0:-0}
      new=$(tail -n +"$((n0 + 1))" "$L/$f" 2>/dev/null)
      c=$(printf '%s\n' "$new" | grep -ciE 'error|traceback')
      printf '    %-30s %s dong moi, %s dong loi\n' "$f" "$(printf '%s\n' "$new" | grep -c .)" "$c"
      if [ "$c" -gt 0 ]; then bad=1; printf '%s\n' "$new" | grep -iE -A2 'error|traceback' | head -12 | cut -c1-200 | sed 's/^/        /'; fi
    done
    echo "    dang chay: $(readlink /opt/truenest/app/current/$E)"
    # Bao dung luong (rac test, cache) moi lan deploy; vuot nguong chi canh bao, khong lam hong deploy
    if [ -x /usr/local/sbin/truenest-disk-guard ]; then /usr/local/sbin/truenest-disk-guard report | sed 's/^/  /'
    else echo "    CANH BAO: chua cai /usr/local/sbin/truenest-disk-guard (deploy/vps/disk_guard.sh)"; fi
    rm -f "$M"
    exit $bad
    ;;
  *) echo "dung: staging_check.sh mark|check [staging|prod]"; exit 2 ;;
esac
