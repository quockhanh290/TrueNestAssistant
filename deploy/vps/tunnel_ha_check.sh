#!/usr/bin/env bash
# tunnel_ha_check.sh [--env staging|prod] [--url URL] [--mode all|stop|kill|restart] [--runs 3] [--minutes 10]
#                    [--stop-minutes 5] [--dry-run]
# Cong kiem HA hai ban duong ham (TUNNELWATCH vong 3, nang cap EDGERETRY 10/12/2026). Chay bang root tren VPS, SAU deploy:
#   ssh root@VPS 'bash -s -- --env staging' < deploy/vps/tunnel_ha_check.sh        # day du: 3 kieu x 3 lan x 10 phut = 90 phut
#   ssh root@VPS 'bash -s -- --env staging --mode stop --runs 1 --minutes 3' < deploy/vps/tunnel_ha_check.sh   # chay ngan
# Ba kieu su co, moi lan chay <minutes> phut, nham luan phien ban A / ban B giua cac lan:
#   stop    SIGSTOP mot ban luc 0:30, giu <stop-minutes> phut, roi SIGCONT      (ban "treo" - kieu kho nhat)
#   kill    SIGKILL mot ban luc 0:30 (systemd tu khoi dong lai sau RestartSec)
#   restart systemctl restart mot ban luc 0:30 va luc 5:30
# Trong luc do, CU MOI 1 GIAY goi tu NGOAI ca <URL>/v3/ va <URL>/api/health, dem so lan khac 200 va in phan bo header
# X-Edge-Retry (co Worker EDGERETRY moi co header; khong co thi hien "-"). DAT = 0 lan khac 200 o moi lan (exit 0);
# khong dat exit 1; khong chay duoc (ban chua san sang...) exit 2.
# Chi dung toi hai unit duong ham cua <env> (truenest-tunnel-named-<env>.service va ...-b.service) va timer
# truenest-tunnel-watch@<env> (tam dung de bo canh khong restart ban dang bi lam kho; bat lai khi xong).
# Bi ngat (Ctrl-C, ssh dut, loi): trap SIGCONT, bat lai unit nao khong active, bat lai timer, dung vong goi URL.
# GHI NHAN 10/12 (lan chay dau, chua co Worker): 115 lan goi, 1 loi 502 o +36 giay (5 giay sau SIGSTOP) roi 0 loi -> Cloudflare can ~5-10 giay
# moi bo duoc ket noi cua ban bi treo. Do la dac tinh cua Cloudflare; Worker EDGERETRY + api2.js tu thu lai de nguoi dung khong thay.
set -uo pipefail

ENV_NAME=staging; URL=""; MODE=all; RUNS=3; MIN=10; STOPMIN=5; DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --env) ENV_NAME="$2"; shift 2 ;;
    --url) URL="$2"; shift 2 ;;
    --mode) MODE="$2"; shift 2 ;;
    --runs) RUNS="$2"; shift 2 ;;
    --minutes) MIN="$2"; shift 2 ;;
    --stop-minutes) STOPMIN="$2"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    *) echo "dung: tunnel_ha_check.sh [--env staging|prod] [--url URL] [--mode all|stop|kill|restart] [--runs N] [--minutes N] [--stop-minutes N] [--dry-run]" >&2; exit 2 ;;
  esac
done
case "$ENV_NAME" in staging) PA=20251; PB=20253 ;; prod) PA=20252; PB=20254 ;; *) echo "env la staging hoac prod" >&2; exit 2 ;; esac
case "$MODE" in all) MODES="stop kill restart" ;; stop|kill|restart) MODES="$MODE" ;; *) echo "mode: all|stop|kill|restart" >&2; exit 2 ;; esac
UA="truenest-tunnel-named-$ENV_NAME.service"
UB="truenest-tunnel-named-$ENV_NAME-b.service"
if [ -z "$URL" ]; then
  URL="$(grep -E '^WEBAPP_URL=' "/etc/truenest/$ENV_NAME.env" 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '"' | sed 's#/$##')"
fi
case "$URL" in https://*) ;; *) echo "can --url https://... (khong doc duoc WEBAPP_URL)" >&2; exit 2 ;; esac

TOTAL=$((MIN * 60)); EVENT_AT=30; SECOND_AT=$((EVENT_AT + STOPMIN * 60))
echo "env=$ENV_NAME url=$URL modes=[$MODES] runs=$RUNS moi lan=${TOTAL}s (goi /v3/ + /api/health moi 1 giay)"
echo "  stop: SIGSTOP luc ${EVENT_AT}s, SIGCONT luc ${SECOND_AT}s | kill: SIGKILL luc ${EVENT_AT}s | restart: luc ${EVENT_AT}s va ${SECOND_AT}s"
if [ "$DRY" = 1 ]; then echo "(dry-run: khong lam gi)"; exit 0; fi

ready() { curl -s --max-time 3 "http://127.0.0.1:$1/ready" | grep -Eq '"readyConnections":[1-9]'; }
wait_both_ready() {
  local i=0
  while [ "$i" -lt 60 ]; do ready "$PA" && ready "$PB" && return 0; sleep 2; i=$((i + 1)); done
  return 1
}
wait_both_ready || { echo "LOI: hai ban chua cung san sang (/ready) -> khong chay cong kiem" >&2; exit 2; }

WATCH_TIMER="truenest-tunnel-watch@$ENV_NAME.timer"; WATCH_WAS_ON=0
if systemctl is-active --quiet "$WATCH_TIMER"; then WATCH_WAS_ON=1; systemctl stop "$WATCH_TIMER"; echo "tam dung $WATCH_TIMER (se bat lai khi xong)"; fi
STOPPED_PID=""; LOOP_PID=""; LOG="$(mktemp /tmp/truenest-ha-check.XXXXXX)"; HDR="$(mktemp /tmp/truenest-ha-hdr.XXXXXX)"
cleanup() {
  [ -n "$STOPPED_PID" ] && kill -CONT "$STOPPED_PID" 2>/dev/null
  [ -n "$LOOP_PID" ] && kill "$LOOP_PID" 2>/dev/null
  for u in "$UA" "$UB"; do systemctl is-active --quiet "$u" || systemctl start "$u"; done
  [ "$WATCH_WAS_ON" = 1 ] && systemctl start "$WATCH_TIMER"
  rm -f "$LOG" "$HDR"
}
trap 'cleanup; exit 130' INT TERM HUP
trap cleanup EXIT

probe() {  # probe <label> <path>: ghi "epoch label code x-edge-retry"
  local code retry
  code="$(curl -s -D "$HDR" -o /dev/null --max-time 5 -w '%{http_code}' "$URL$2" || true)"
  retry="$(tr -d '\r' < "$HDR" 2>/dev/null | awk -F': ' 'tolower($1)=="x-edge-retry"{print $2}' | tail -1)"
  echo "$(date +%s) $1 ${code:-000} ${retry:--}" >> "$LOG"
  : > "$HDR"
}
probe_loop() { while :; do probe v3 /v3/; probe health /api/health; sleep 1; done; }

total_bad=0; summary=""
run_one() {  # run_one <mode> <n>
  local mode="$1" n="$2" unit port
  if [ $((n % 2)) -eq 1 ]; then unit="$UA"; port="$PA"; else unit="$UB"; port="$PB"; fi
  wait_both_ready || { echo "LOI: hai ban khong cung /ready truoc lan $mode#$n" >&2; return 2; }
  : > "$LOG"; local start did1=0 did2=0 T pid
  probe_loop & LOOP_PID=$!
  start=$(date +%s)
  echo "== $mode #$n tren $unit"
  while :; do
    T=$(( $(date +%s) - start ))
    [ "$T" -ge "$TOTAL" ] && break
    if [ "$did1" = 0 ] && [ "$T" -ge "$EVENT_AT" ]; then
      case "$mode" in
        stop) pid="$(systemctl show -p MainPID --value "$unit")"; [ -n "$pid" ] && [ "$pid" != 0 ] && { kill -STOP "$pid"; STOPPED_PID="$pid"; echo "[$T s] SIGSTOP $unit (pid $pid)"; } ;;
        kill) pid="$(systemctl show -p MainPID --value "$unit")"; [ -n "$pid" ] && [ "$pid" != 0 ] && { kill -KILL "$pid"; echo "[$T s] SIGKILL $unit (pid $pid)"; } ;;
        restart) systemctl restart "$unit"; echo "[$T s] restart $unit" ;;
      esac
      did1=1
    fi
    if [ "$did2" = 0 ] && [ "$T" -ge "$SECOND_AT" ]; then
      case "$mode" in
        stop) if [ -n "$STOPPED_PID" ]; then kill -CONT "$STOPPED_PID" 2>/dev/null || echo "(ghi nhan: tien trinh $STOPPED_PID da het, khong phai loi cong kiem)"; STOPPED_PID=""; echo "[$T s] SIGCONT $unit"; fi ;;
        restart) systemctl restart "$unit"; echo "[$T s] restart $unit lan 2" ;;
      esac
      did2=1
    fi
    sleep 1
  done
  kill "$LOOP_PID" 2>/dev/null; wait "$LOOP_PID" 2>/dev/null; LOOP_PID=""
  [ -n "$STOPPED_PID" ] && { kill -CONT "$STOPPED_PID" 2>/dev/null; STOPPED_PID=""; }
  local N BAD
  N="$(wc -l < "$LOG")"; BAD="$(awk '$3!=200' "$LOG" | wc -l)"
  echo "   so lan goi: $N, khac 200: $BAD; phan bo X-Edge-Retry: $(awk '{c[$4]++} END{for(k in c) printf "%s=%d ", k, c[k]}' "$LOG")"
  awk -v s="$start" '$3!=200 {print "   loi luc +" ($1-s) "s: " $2 " ma " $3 " (x-edge-retry " $4 ")"}' "$LOG" | head -20
  total_bad=$((total_bad + BAD)); summary="$summary $mode#$n:$BAD/$N"
  [ "$N" -gt 0 ]
}

rc=0
for m in $MODES; do
  for n in $(seq 1 "$RUNS"); do run_one "$m" "$n" || rc=2; done
done
echo "tong khac 200:$total_bad  (moi lan:$summary)"
if [ "$rc" = 0 ] && [ "$total_bad" -eq 0 ]; then echo "DAT"; exit 0; fi
[ "$rc" = 2 ] && { echo "KHONG CHAY DUOC DAY DU"; exit 2; }
echo "KHONG DAT"; exit 1
