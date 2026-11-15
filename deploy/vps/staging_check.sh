#!/bin/bash
# Kiem ban thu (staging) sau deploy. Goi tu deploy-staging.ps1 qua "ssh ... bash -s <mode>" (doc tu stdin).
#   mark  : ghi so dong hien co cua tung log vao /tmp/truenest-staging-mark (TRUOC deploy)
#   check : in trang thai 4 unit, health, va so dong loi CHI trong phan log ghi them sau mark
# Khong in noi dung env/token.
L=/var/lib/truenest/staging/logs
M=/tmp/truenest-staging-mark
LOGS="bot.log renter_bot.log webapp.log"
case "$1" in
  mark)
    : > "$M"
    for f in $LOGS; do echo "$f $(wc -l < "$L/$f" 2>/dev/null || echo 0)" >> "$M"; done
    ;;
  check)
    for u in truenest-web@staging truenest-bot@staging truenest-renter@staging truenest-tunnel-staging; do
      printf '    %-28s %s\n' "$u" "$(systemctl is-active "$u")"
    done
    printf '    %-28s %s\n' health "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:18081/api/health)"
    bad=0
    for f in $LOGS; do
      n0=$(awk -v f="$f" '$1==f{print $2}' "$M" 2>/dev/null); n0=${n0:-0}
      new=$(tail -n +"$((n0 + 1))" "$L/$f" 2>/dev/null)
      c=$(printf '%s\n' "$new" | grep -ciE 'error|traceback')
      printf '    %-28s %s dong moi, %s dong loi\n' "$f" "$(printf '%s\n' "$new" | grep -c .)" "$c"
      if [ "$c" -gt 0 ]; then bad=1; printf '%s\n' "$new" | grep -iE -A2 'error|traceback' | head -12 | cut -c1-200 | sed 's/^/        /'; fi
    done
    echo "    dang chay: $(readlink /opt/truenest/app/current/staging)"
    # Bao dung luong (rac test, cache) moi lan deploy; vuot nguong chi canh bao, khong lam hong deploy
    if [ -x /usr/local/sbin/truenest-disk-guard ]; then /usr/local/sbin/truenest-disk-guard report | sed 's/^/  /'
    else echo "    CANH BAO: chua cai /usr/local/sbin/truenest-disk-guard (deploy/vps/disk_guard.sh)"; fi
    rm -f "$M"
    exit $bad
    ;;
  *) echo "dung: staging_check.sh mark|check"; exit 2 ;;
esac
