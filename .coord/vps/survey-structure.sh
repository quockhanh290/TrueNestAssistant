#!/usr/bin/env bash
# TrueNest VPS - khao sat CAU TRUC (chi doc, khong sua, khong in bi mat).
# Chay: bash survey-structure.sh > /tmp/tn_survey.txt 2>&1 ; roi dan noi dung /tmp/tn_survey.txt lai.
set -u
mask() { grep -viE 'key|token|secret|passw|pwd|auth' ; }
sec() { echo; echo "=== $1 ==="; }

sec "1. May / HDH / Python"
date; uname -a; head -3 /etc/os-release; nproc; free -m
timedatectl 2>/dev/null | head -4
python3 --version; ls /usr/bin/python3* 2>/dev/null | tr '\n' ' '; echo
command -v git sqlite3 rsync caddy nginx uv docker ufw fail2ban rclone 2>/dev/null

sec "2. Disk / mount"
df -h | grep -vE 'tmpfs|udev|loop'
lsblk -o NAME,SIZE,TYPE,MOUNTPOINT 2>/dev/null | head -15

sec "3. User & nhom (UID>=1000, va user dich vu)"
awk -F: '$3>=1000 && $3<65000 {print $1" uid="$3" home="$6" shell="$7}' /etc/passwd
getent group sudo | cut -d: -f1,4
echo "--- ban dang la: $(whoami) ---"; id

sec "4. Cay thu muc Radar & cac cho hay dat app (chi 2 cap, khong doc noi dung)"
for d in /opt /srv /var/lib /var/www /home/*; do
  [ -d "$d" ] && { echo "## $d"; ls -la "$d" 2>/dev/null | head -25; }
done
echo "## /etc (chi muc co ten radar|truenest|caddy|nginx)"
ls -d /etc/*radar* /etc/*truenest* /etc/caddy /etc/nginx 2>/dev/null

sec "5. Dich vu systemd Radar dang dung (ten, user, WorkingDirectory) - de bat chuoc quy uoc"
systemctl list-units --type=service --state=running --no-pager 2>/dev/null | head -30
for u in $(systemctl list-unit-files --no-pager 2>/dev/null | awk '/radar/ {print $1}'); do
  echo "## $u"; systemctl cat "$u" 2>/dev/null | grep -E '^(User|Group|WorkingDirectory|ExecStart|Restart|MemoryMax|CPUQuota|Slice|EnvironmentFile)=' | mask
done
echo "--- timers ---"; systemctl list-timers --no-pager 2>/dev/null | head -15

sec "6. Cron (da loc dong co key/token/secret)"
crontab -l 2>/dev/null | mask | head -30
ls /etc/cron.d 2>/dev/null; cat /etc/cron.d/* 2>/dev/null | mask | head -30

sec "7. Cong dang nghe va tuong lua"
ss -ltnp 2>/dev/null
ufw status verbose 2>/dev/null || echo "ufw: khong doc duoc (can sudo) hoac khong co"

sec "8. Proxy 80/443"
ss -ltn 2>/dev/null | grep -E ':(80|443)\s' || echo "80/443: trong"
for f in /etc/caddy/Caddyfile /etc/nginx/sites-enabled/*; do
  [ -f "$f" ] && { echo "## $f"; mask < "$f" | head -40; }
done

sec "9. Quy uoc Radar: venv, log, env (chi ten tep + quyen, KHONG noi dung)"
ls -la /etc/*radar*/ /opt/*radar*/ 2>/dev/null | head -20
journalctl --disk-usage 2>/dev/null
ls -la /var/log 2>/dev/null | grep -iE 'radar|truenest'

sec "10. Backup hien co"
ls -la /var/backups 2>/dev/null | head -10
command -v rclone >/dev/null && rclone listremotes 2>/dev/null

sec "11. Bao mat co ban"
grep -E '^(PermitRootLogin|PasswordAuthentication|Port)\b' /etc/ssh/sshd_config /etc/ssh/sshd_config.d/* 2>/dev/null
last -n 5 2>/dev/null | head -6
echo "=== XONG ==="
