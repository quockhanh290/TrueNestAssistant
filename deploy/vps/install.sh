#!/usr/bin/env bash
# install.sh [--dry-run] [--force-registry]
# Chep unit/slice/bin/registry vao dung cho. Chay BANG TAY bang root, KHONG tu chay.
# Khong enable, khong start gi; chi daemon-reload. Khong dung toi radar-* hay Caddy.
# NGOAI LE enable (muc 7, 8, 9, 10):
# - muc 7 (BACKUP 07/12, Khanh duyet "Bat sao luu ngay"): truenest-backup-local@<env>.timer cho env da co <env>.env + DB,
#   de sao luu 6 gio tu bat sau moi deploy ma khong ai phai nho bat tay.
# - muc 8 (TUNNELWATCH 10/12): truenest-tunnel-watch@<env>.timer + ban B duong ham; muc 9: truenest-memwatch@<env>.timer.
# - muc 10 (MARKETAI 12/12, dieu phoi duyet): truenest-market@staging.timer + truenest-market-ai@staging.timer, CHI staging.
# Co san tren VPS (khong lam lai): user truenest, /opt/truenest/{app,releases,bin,python,venv}, /etc/truenest, /var/lib/truenest/{prod,staging}.
set -euo pipefail

DRY=0; FORCE_REG=0
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;;
    --force-registry) FORCE_REG=1 ;;
    *) echo "dung: install.sh [--dry-run] [--force-registry]" >&2; exit 2 ;;
  esac
done

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TN_ROOT="${TN_ROOT:-/opt/truenest}"
TN_ETC="${TN_ETC:-/etc/truenest}"
TN_VAR="${TN_VAR:-/var/lib/truenest}"
UNIT_DIR="${TN_UNIT_DIR:-/etc/systemd/system}"
SUDOERS="${TN_SUDOERS:-/etc/sudoers.d/truenest-ops}"
PY="${TN_PYTHON:-$TN_ROOT/venv/bin/python}"
[ -x "$PY" ] || PY="$(command -v python3)"

run() { if [ "$DRY" = 1 ]; then printf '[dry-run] %s\n' "$*"; else "$@"; fi; }
if [ "$DRY" != 1 ] && [ "$(id -u)" -ne 0 ]; then echo "can quyen root (hoac --dry-run)" >&2; exit 1; fi
id truenest >/dev/null 2>&1 || { [ "$DRY" = 1 ] && echo "canh bao: chua co user truenest" || { echo "thieu user truenest" >&2; exit 1; }; }

echo "== 1. thu muc"
for d in "$TN_ROOT/app/current" "$TN_ROOT/releases" "$TN_ROOT/bin"; do
  run install -d -o truenest -g truenest -m 0750 "$d"
done
for e in prod staging ops; do
  run install -d -o truenest -g truenest -m 0750 "$TN_VAR/$e" "$TN_VAR/$e/logs"
done
run install -d -o truenest -g truenest -m 0750 "$TN_VAR/ops/alerts"
for e in prod staging; do run install -d -o truenest -g truenest -m 0750 "$TN_VAR/$e/photos" "$TN_VAR/$e/backups"; done
for e in prod staging; do
  run install -d -o truenest -g truenest -m 0750 "$TN_VAR/$e/bridge"
  run install -d -o truenest -g truenest -m 0700 "$TN_VAR/$e/bridge/zalo"
  run install -d -o truenest -g truenest -m 0700 "$TN_VAR/$e/bridge/wa"
done

echo "== 2. script"
for f in deploy.sh opsctl opsreport backup_r2.sh restore_r2.sh r2_tool.py; do run install -o truenest -g truenest -m 0755 "$SRC/$f" "$TN_ROOT/bin/$f"; done
run install -o truenest -g truenest -m 0644 "$SRC/r2_lib.sh" "$TN_ROOT/bin/r2_lib.sh"
# root chay (timer) nen dat ngoai /opt/truenest/bin: truenest ghi duoc thu muc do -> thay duoc tep = leo quyen root
run install -o root -g root -m 0755 "$SRC/disk_guard.sh" /usr/local/sbin/truenest-disk-guard
# watcher quick tunnel cung chay bang root (03/12): truoc day cai tay vao /opt/truenest/bin (truenest ghi duoc) -> doi sang day
run install -o root -g root -m 0755 "$SRC/tunnel_staging_sync.sh" /usr/local/sbin/truenest-tunnel-staging-sync
run rm -f "$TN_ROOT/bin/tunnel_staging_sync.sh"

echo "== 3. registry + mau env"
if [ -e "$TN_ETC/registry.toml" ] && [ "$FORCE_REG" != 1 ]; then
  echo "giu $TN_ETC/registry.toml hien co (them --force-registry de ghi de)"
else
  run install -o root -g truenest -m 0640 "$SRC/registry.toml" "$TN_ETC/registry.toml"
fi
run install -o root -g truenest -m 0640 "$SRC/env.example" "$TN_ETC/env.example"
run install -o root -g truenest -m 0640 "$SRC/r2.env.example" "$TN_ETC/r2.env.example"
run install -o root -g truenest -m 0640 "$SRC/ops.env.example" "$TN_ETC/ops.env.example"
echo "   (tao prod.env/staging.env tu env.example, chmod 640, dien token — KHONG nam trong repo)"

echo "== 4. unit + slice"
for f in "$SRC"/truenest*.service "$SRC"/truenest*.timer "$SRC"/truenest*.slice; do
  run install -o root -g root -m 0644 "$f" "$UNIT_DIR/$(basename "$f")"
done

echo "== 5. sudoers (danh sach cho phep sinh tu registry, moi unit mot dong, khong ky tu thay the)"
REG="$SRC/registry.toml"
[ -e "$TN_ETC/registry.toml" ] && [ "$FORCE_REG" != 1 ] && REG="$TN_ETC/registry.toml"
TMP="$(mktemp)"; trap 'rm -f "$TMP"' EXIT
{
  echo "# Sinh boi install.sh tu registry.toml. KHONG sua tay."
  echo "# truenest chi duoc start/stop dung cac unit truenest-* liet ke ben duoi, khong cho root shell."
  TN_REGISTRY="$REG" TN_PYTHON="$PY" "$SRC/opsctl" _registry | cut -f3 | while read -r u; do
    printf 'truenest ALL=(root) NOPASSWD: /usr/bin/systemctl start %s, /usr/bin/systemctl stop %s\n' "$u" "$u"
  done
  # TUNNELWATCH 10/12: bo canh duong ham (user truenest) chi duoc restart DUNG hai unit duong ham co ten, khong tham so khac
  for t in staging prod; do
    printf 'truenest ALL=(root) NOPASSWD: /usr/bin/systemctl restart truenest-tunnel-named-%s.service\n' "$t"
    printf 'truenest ALL=(root) NOPASSWD: /usr/bin/systemctl restart truenest-tunnel-named-%s-b.service\n' "$t"
  done
} >"$TMP"
cat "$TMP"
if command -v visudo >/dev/null; then visudo -cf "$TMP" >/dev/null && echo "visudo: cu phap OK" || { echo "visudo: LOI cu phap" >&2; exit 1; }; fi
run install -o root -g root -m 0440 "$TMP" "$SUDOERS"

echo "== 6. daemon-reload"
run systemctl daemon-reload

echo "== 7. sao luu cuc bo 6 gio (ngoai le enable, BACKUP 07/12)"
for e in prod staging; do
  if [ -f "$TN_ETC/$e.env" ] && [ -f "$TN_VAR/$e/broker_bot.db" ]; then
    run systemctl enable --now "truenest-backup-local@$e.timer"
  else
    echo "   $e: chua co $e.env hoac DB -> khong bat truenest-backup-local@$e.timer"
  fi
done

echo "== 8. canh duong ham co ten (TUNNELWATCH 10/12, ngoai le enable thu hai)"
for e in prod staging; do
  if [ -f "$TN_ETC/cloudflared-$e.token" ] && [ -f "$TN_ETC/$e.env" ] && systemctl is-enabled "truenest-web@$e.service" >/dev/null 2>&1; then
    run systemctl enable --now "truenest-tunnel-watch@$e.timer"
    # vong 3: ban B song song (cung token); chi bat khi ban A da enable (set-tunnel-token.ps1 bat ban A)
    if systemctl is-enabled "truenest-tunnel-named-$e.service" >/dev/null 2>&1; then
      run systemctl enable --now "truenest-tunnel-named-$e-b.service"
      # Ban A cu van nam slice cu cho toi khi restart: cho ban B san sang (/ready, toi da 60 giay) roi moi restart A -> khong mat dich vu
      if [ "$DRY" != 1 ] && [ "$(systemctl show -p Slice --value "truenest-tunnel-named-$e.service")" != "truenest-tunnel-a.slice" ]; then
        pb=20253; [ "$e" = prod ] && pb=20254
        for _ in $(seq 1 30); do
          curl -s --max-time 2 "http://127.0.0.1:$pb/ready" | grep -Eq '"readyConnections":[1-9]' && break
          sleep 2
        done
        if curl -s --max-time 2 "http://127.0.0.1:$pb/ready" | grep -Eq '"readyConnections":[1-9]'; then
          systemctl restart "truenest-tunnel-named-$e.service"
        else
          echo "   $e: ban B chua san sang -> KHONG restart ban A (van o slice cu), bao dieu phoi"
        fi
      fi
    fi
  else
    echo "   $e: thieu token duong ham / $e.env / web@$e chua enable -> khong bat truenest-tunnel-watch@$e.timer"
  fi
done

echo "== 9. lich su bo nho (TUNNELWATCH vong 2, ngoai le enable thu ba)"
for e in prod staging; do
  # MEMWATCHPROD 12/12: prod.env + logs co san tu 05/12 nhung app/current/prod chua co (chua cat prod) -> service
  # lui 200/CHDIR moi 5 phut. Them dieu kien thu muc ma nguon cua env (giong muc 7 doi DB, muc 10 doi env).
  if [ -f "$TN_ETC/$e.env" ] && [ -d "$TN_VAR/$e/logs" ] && [ -d "$TN_ROOT/app/current/$e" ]; then
    run systemctl enable --now "truenest-memwatch@$e.timer"
  else
    echo "   $e: chua co $e.env / thu muc logs / app/current/$e -> khong bat truenest-memwatch@$e.timer"
    if systemctl is-enabled "truenest-memwatch@$e.timer" >/dev/null 2>&1; then
      echo "   $e: truenest-memwatch@$e.timer dang bat ma chua co $e -> chay lenh tat trong deploy/vps/README.md (muc memwatch)"
    fi
  fi
done

echo "== 10. ban tin thi truong + AI doc tin (MARKETAI 12/12, ngoai le enable thu tu; chi staging)"
# MARKETAI 12/12, dieu phoi duyet; prod khong bat
if [ -f "$TN_ETC/staging.env" ]; then
  run systemctl enable --now "truenest-market@staging.timer"
  run systemctl enable --now "truenest-market-ai@staging.timer"
else
  echo "   staging: chua co staging.env -> khong bat truenest-market@staging.timer / truenest-market-ai@staging.timer"
fi

cat <<'MSG'

Xong buoc cai. Chua bat gi. Tiep theo (bang tay):
  1. Tao /etc/truenest/prod.env tu env.example (thay ENVNAME, dien token), chmod 640, chown root:truenest.
  2. cd /opt/truenest/app && git clone/pull ma nguon; sudo -u truenest /opt/truenest/bin/deploy.sh main prod  (se bao loi neu chua enable don vi nao: enable truoc, xem README)
  3. systemctl enable --now truenest-web@prod truenest-bot@prod  (renter khi co token)
  4. Ten mien staging: duong ham co ten (truenest-tunnel-named-staging, docs/ops/staging-domain-2026-12-03.md), khong Caddy.
MSG
