#!/usr/bin/env bash
# tunnel_ha_check.sh [--env staging] [--url URL] [--minutes 10] [--stop-minutes 5] [--dry-run]
# Cong kiem hai ban duong ham (TUNNELWATCH vong 3, 10/12/2026). Chay bang root tren VPS, SAU deploy:
#   ssh root@VPS 'bash -s -- --env staging' < deploy/vps/tunnel_ha_check.sh
# Trong <minutes> phut, cu 5 giay GET <URL>/api/health tu NGOAI, dem so lan khac 200. Dong thoi:
#   (a) phut 0:30  -> SIGSTOP tien trinh ban A, giu <stop-minutes> phut, roi SIGCONT
#   (b) sau khi A /ready tro lai -> restart ban B
# GHI NHAN 10/12 (lan chay dau tren staging): 115 lan goi, 1 loi 502 o giay +36 (5 giay sau SIGSTOP) roi 0 loi suot 5 phut treo
# va luc restart B -> Cloudflare can ~5-10 giay moi bo duoc ket noi cua ban bi treo. Cua so nay la dac tinh cua Cloudflare, khong
# phai loi cua script; lop goi API cua app (api2.js) da tu thu lai 502/503 sau 1, 2, 3 giay nen nguoi dung that it thay.
# Script TAM DUNG timer truenest-tunnel-watch@<env> trong luc chay (neu dang bat) de bo canh khong restart ban A dang bi treo
# (lan dau no restart A -> SIGCONT bao "No such process"; do la bo canh lam, khong phai loi). Xong thi bat lai.
# DAT = 0 lan khac 200 (exit 0). Khong dat exit 1; khong chay duoc (ban chua san sang...) exit 2.
# Chi dung toi hai unit duong ham cua <env>: truenest-tunnel-named-<env>.service va ...-b.service.
# Bi ngat (Ctrl-C, ssh dut, loi): trap SIGCONT ban A, bat lai ban nao khong active, dung vong goi URL.
set -uo pipefail

ENV_NAME=staging; URL=""; MIN=10; STOPMIN=5; DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --env) ENV_NAME="$2"; shift 2 ;;
    --url) URL="$2"; shift 2 ;;
    --minutes) MIN="$2"; shift 2 ;;
    --stop-minutes) STOPMIN="$2"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    *) echo "dung: tunnel_ha_check.sh [--env staging|prod] [--url URL] [--minutes N] [--stop-minutes N] [--dry-run]" >&2; exit 2 ;;
  esac
done
case "$ENV_NAME" in staging) PA=20251; PB=20253 ;; prod) PA=20252; PB=20254 ;; *) echo "env la staging hoac prod" >&2; exit 2 ;; esac
UA="truenest-tunnel-named-$ENV_NAME.service"
UB="truenest-tunnel-named-$ENV_NAME-b.service"
if [ -z "$URL" ]; then
  URL="$(grep -E '^WEBAPP_URL=' "/etc/truenest/$ENV_NAME.env" 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '"' | sed 's#/$##')"
fi
case "$URL" in https://*) ;; *) echo "can --url https://... (khong doc duoc WEBAPP_URL)" >&2; exit 2 ;; esac

TOTAL=$((MIN * 60)); STOP_AT=30; CONT_AT=$((STOP_AT + STOPMIN * 60))
echo "env=$ENV_NAME url=$URL tong=${TOTAL}s: SIGSTOP $UA luc ${STOP_AT}s, SIGCONT luc ${CONT_AT}s, roi restart $UB"
if [ "$DRY" = 1 ]; then echo "(dry-run: khong lam gi)"; exit 0; fi

ready() { curl -s --max-time 3 "http://127.0.0.1:$1/ready" | grep -Eq '"readyConnections":[1-9]'; }
ready "$PA" && ready "$PB" || { echo "LOI: hai ban chua cung san sang (/ready) -> khong chay cong kiem" >&2; exit 2; }

WATCH_TIMER="truenest-tunnel-watch@$ENV_NAME.timer"; WATCH_WAS_ON=0
if systemctl is-active --quiet "$WATCH_TIMER"; then WATCH_WAS_ON=1; systemctl stop "$WATCH_TIMER"; echo "tam dung $WATCH_TIMER (se bat lai khi xong)"; fi
STOPPED_PID=""; LOOP_PID=""; LOG="$(mktemp /tmp/truenest-ha-check.XXXXXX)"
cleanup() {
  [ -n "$STOPPED_PID" ] && kill -CONT "$STOPPED_PID" 2>/dev/null
  [ -n "$LOOP_PID" ] && kill "$LOOP_PID" 2>/dev/null
  for u in "$UA" "$UB"; do systemctl is-active --quiet "$u" || systemctl start "$u"; done
  [ "$WATCH_WAS_ON" = 1 ] && systemctl start "$WATCH_TIMER"
}
trap 'cleanup; rm -f "$LOG"; exit 130' INT TERM HUP
trap 'cleanup; rm -f "$LOG"' EXIT

probe_loop() {
  while :; do
    code="$(curl -s -o /dev/null --max-time 5 -w '%{http_code}' "$URL/api/health" || true)"
    echo "$(date +%s) ${code:-000}" >> "$LOG"
    sleep 5
  done
}
probe_loop & LOOP_PID=$!

START=$(date +%s); did_stop=0; did_cont=0; did_restart=0
while :; do
  T=$(( $(date +%s) - START ))
  [ "$T" -ge "$TOTAL" ] && break
  if [ "$did_stop" = 0 ] && [ "$T" -ge "$STOP_AT" ]; then
    STOPPED_PID="$(systemctl show -p MainPID --value "$UA")"
    if [ -z "$STOPPED_PID" ] || [ "$STOPPED_PID" = 0 ]; then echo "LOI: khong thay PID cua $UA" >&2; exit 2; fi
    kill -STOP "$STOPPED_PID"; did_stop=1; echo "[$T s] SIGSTOP $UA (pid $STOPPED_PID)"
  fi
  if [ "$did_stop" = 1 ] && [ "$did_cont" = 0 ] && [ "$T" -ge "$CONT_AT" ]; then
    kill -CONT "$STOPPED_PID" 2>/dev/null || echo "(ghi nhan: tien trinh $STOPPED_PID da het, khong phai loi cong kiem)"
    STOPPED_PID=""; did_cont=1; echo "[$T s] SIGCONT $UA"
  fi
  if [ "$did_cont" = 1 ] && [ "$did_restart" = 0 ] && ready "$PA"; then
    systemctl restart "$UB"; did_restart=1; echo "[$T s] restart $UB"
  fi
  sleep 2
done

[ "$did_restart" = 1 ] || echo "CANH BAO: ban B chua duoc restart (A khong tro lai /ready kip) -> khong dat day du" >&2
N="$(wc -l < "$LOG")"; BAD="$(awk '$2!=200' "$LOG" | wc -l)"
echo "so lan goi: $N, khac 200: $BAD"
awk '$2!=200 {print "  loi luc +" ($1-'"$START"') "s: ma " $2}' "$LOG" | head -20
if [ "$BAD" -eq 0 ] && [ "$did_restart" = 1 ] && [ "$N" -gt 0 ]; then echo "DAT"; exit 0; fi
echo "KHONG DAT"; exit 1
