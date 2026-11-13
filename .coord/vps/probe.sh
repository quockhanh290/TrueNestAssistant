#!/usr/bin/env bash
# Read-only probe for the shared Radar VPS (103.82.26.218). Thay <ACCOUNT> bang R2 account id.
set -u
echo "=== A. May ==="
date; uname -a; cat /etc/os-release | head -3
nproc; free -m; df -h /; df -h /var/lib 2>/dev/null
echo "--- Python ---"; python3 --version; ls /usr/bin/python3* 2>/dev/null; command -v uv pip3 git sqlite3 rsync caddy nginx 2>/dev/null
echo "--- Gio/ngay ---"; timedatectl 2>/dev/null | head -4
echo; echo "=== B. Cong dang nghe ==="
ss -ltnp 2>/dev/null
echo "--- Dich vu chay ---"
systemctl list-units --type=service --state=running --no-pager 2>/dev/null | head -40
echo "--- ufw ---"; (ufw status 2>/dev/null || echo "ufw khong doc duoc/khong co")
echo; echo "=== C. Tai Radar ==="
ps -eo pid,user,rss,pcpu,etime,comm --sort=-rss | head -8
uptime
echo; echo "=== D. Do tre mang: 20 lan, p50/p95 ==="
probe() {
  : > /tmp/tn_probe_$1.txt; fail=0
  for i in $(seq 1 20); do
    out=$(curl -s -o /dev/null -m 10 -w '%{time_connect} %{time_total} %{http_code}' "$2") || fail=$((fail+1))
    echo "$out" >> /tmp/tn_probe_$1.txt
    sleep 0.3
  done
  echo "[$1] $2  loi_ket_noi=$fail"
  for col in 1 2; do
    nm=$([ $col = 1 ] && echo time_connect || echo time_total)
    sort -n -k$col /tmp/tn_probe_$1.txt | awk -v c=$col -v n=$nm '{a[NR]=$c} END{printf "  %s  p50=%.0fms  p95=%.0fms  max=%.0fms\n", n, a[int(NR*0.5)+1]*1000, a[int(NR*0.95)]*1000, a[NR]*1000}'
  done
  echo "  ma_http: $(awk '{print $3}' /tmp/tn_probe_$1.txt | sort | uniq -c | tr '\n' ' ')"
}
probe telegram  https://api.telegram.org/
probe anthropic https://api.anthropic.com/
probe r2        https://<ACCOUNT>.r2.cloudflarestorage.com/
echo; echo "=== E. IP VN co bi chan Telegram khong? ==="
echo "IP ra ngoai: $(curl -s -m 8 https://api.ipify.org)"
curl -s -m 10 -w '\nHTTP %{http_code}\n' https://api.telegram.org/bot000000:INVALID/getMe
echo "DNS: $(getent hosts api.telegram.org | head -1)"
curl -s -m 10 -o /dev/null -w 'HTTP %{http_code}\n' https://api.anthropic.com/v1/messages
echo "=== XONG ==="
