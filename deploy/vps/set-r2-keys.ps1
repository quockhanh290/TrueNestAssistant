# Bat sao luu R2 cho staging bang MOT lenh, khong in khoa ra man hinh (dot thu moi gioi 27/11/2026).
# Khanh chay tay tren Windows, o goc repo:  .\deploy\vps\set-r2-keys.ps1
# Truoc do: tao bucket + API token R2 tren Cloudflare (docs/pilot/san-sang-dot-thu-2026-11-27.md, muc C).
# Lenh tu lam:
#  1. Hoi an Access Key ID + Secret Access Key (dan khong hien chu); ten bucket hoi binh thuong.
#  2. Tren VPS: sao luu tep cu (neu co), ghi /etc/truenest/r2.env (640 root:truenest). R2_ACCOUNT_ID lay tu
#     staging.env (da co cho kho anh) neu Khanh de trong.
#  3. Tao /etc/truenest/backup.key neu chua co (600 truenest) va chep MOT ban ve may nay (de cat vao trinh quan ly mat khau).
#  4. Cai drop-in staging cho truenest-backup.service + truenest-restore-test.service, daemon-reload,
#     enable --now 2 timer, chay ngay 1 lan sao luu roi 1 lan thu khoi phuc, in ket qua (khong in khoa).
# Khoa di qua stdin cua ssh, khong nam tren dong lenh, khong ghi tep tam o Windows.
param(
    [string]$VpsHost = 'root@103.82.26.218',
    [string]$KeyFile = "$HOME\.ssh\id_ed25519_vps",
    [string]$BackupKeyCopy = "$HOME\Documents\truenest-backup-staging.key"
)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

function Read-SecretPlain([string]$label) {
    $sec = Read-Host -AsSecureString $label
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr).Trim() }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}

$bucket = (Read-Host 'Ten bucket R2 (vd truenest-backup)').Trim()
$acct = (Read-Host 'R2 Account ID (Enter de dung so da co trong staging.env)').Trim()
$akid = Read-SecretPlain 'Dan Access Key ID'
$secret = Read-SecretPlain 'Dan Secret Access Key'
if ($bucket -notmatch '^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$') { throw "Ten bucket sai dang: $bucket" }
if ($acct -and $acct -notmatch '^[0-9a-f]{32}$') { throw 'Account ID phai la 32 ky tu hex.' }
if ($akid -notmatch '^[0-9a-f]{32}$') { throw 'Access Key ID R2 phai la 32 ky tu hex.' }
if ($secret -notmatch '^[0-9a-f]{64}$') { throw 'Secret Access Key R2 phai la 64 ky tu hex.' }

$b64 = { param($p) [Convert]::ToBase64String([IO.File]::ReadAllBytes($p)) }
$dBackup = & $b64 (Join-Path $here 'r2-staging-backup.conf')
$dRestore = & $b64 (Join-Path $here 'r2-staging-restore-test.conf')

$remote = @"
set -eu
E=/etc/truenest; TS=`$(date +%Y%m%d-%H%M%S)
tr -d '\r' | { read -r B; read -r A; read -r K; read -r S
  [ -n "`$A" ] || A=`$(grep -E '^R2_ACCOUNT_ID=' `$E/staging.env | cut -d= -f2- | tr -d '"')
  [ -n "`$A" ] || { echo 'THIEU R2_ACCOUNT_ID'; exit 3; }
  [ -f `$E/r2.env ] && cp -p `$E/r2.env `$E/r2.env.bak-`$TS
  umask 027
  printf 'R2_ACCOUNT_ID=%s\nR2_BUCKET=%s\nR2_ACCESS_KEY_ID=%s\nR2_SECRET_ACCESS_KEY=%s\n' "`$A" "`$B" "`$K" "`$S" > `$E/r2.env; }
chown root:truenest `$E/r2.env; chmod 640 `$E/r2.env
echo "r2.env: `$(grep -cE '^R2_(ACCOUNT_ID|BUCKET|ACCESS_KEY_ID|SECRET_ACCESS_KEY)=.+' `$E/r2.env)/4 dong co gia tri"
if [ ! -s `$E/backup.key ]; then
  ( umask 077; openssl rand -base64 48 > `$E/backup.key ); chown truenest:truenest `$E/backup.key; chmod 600 `$E/backup.key
  echo 'backup.key: VUA TAO MOI'
else echo 'backup.key: da co, giu nguyen'; fi
echo "backup.key dau van: `$(sha256sum `$E/backup.key | cut -c1-12)"
for u in backup restore-test; do install -d -m 755 /etc/systemd/system/truenest-`$u.service.d; done
echo '$dBackup' | base64 -d > /etc/systemd/system/truenest-backup.service.d/staging.conf
echo '$dRestore' | base64 -d > /etc/systemd/system/truenest-restore-test.service.d/staging.conf
systemctl daemon-reload
systemctl enable --now truenest-backup.timer truenest-restore-test.timer
echo '== chay 1 lan sao luu (toi da 30 phut)'
systemctl start truenest-backup.service || true
systemctl show truenest-backup.service -p Result -p ExecMainStatus --no-pager
L=/var/lib/truenest/staging/logs
echo "last_ok sao luu: `$(cat `$L/backup_r2.last_ok 2>/dev/null | tr '\n' ' ')"
echo '== chay 1 lan thu khoi phuc'
systemctl start truenest-restore-test.service || true
systemctl show truenest-restore-test.service -p Result -p ExecMainStatus --no-pager
echo "last_ok khoi phuc: `$(cat `$L/restore_r2.last_ok 2>/dev/null | tr '\n' ' ')"
tail -n 6 `$L/backup_r2.log 2>/dev/null || true
systemctl list-timers 'truenest-backup*' 'truenest-restore*' --no-pager
"@ -replace "`r", ''

$rb64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($remote))
$runner = "echo $rb64 | base64 -d > /tmp/set-r2.sh && bash /tmp/set-r2.sh; rc=`$?; rm -f /tmp/set-r2.sh; exit `$rc"
"$bucket`n$acct`n$akid`n$secret`n" | ssh -T -i $KeyFile $VpsHost $runner
$rc = $LASTEXITCODE
$akid = $null; $secret = $null
if ($rc -ne 0) { throw "ssh loi (ma $rc). Doc cac dong tren; r2.env cu (neu co) da sao luu thanh r2.env.bak-*." }

# Ban sao khoa ma hoa ra ngoai VPS (mat khoa = khong giai ma duoc ban sao luu nao)
if (-not (Test-Path $BackupKeyCopy)) {
    & scp.exe -q -i $KeyFile "${VpsHost}:/etc/truenest/backup.key" $BackupKeyCopy
    if ($LASTEXITCODE -eq 0) { Write-Host "Da chep backup.key ve $BackupKeyCopy - cat vao trinh quan ly mat khau roi xoa tep nay." }
    else { Write-Host 'CHUA chep duoc backup.key ve may: chep tay bang scp.' -ForegroundColor Yellow }
}
Write-Host ''
Write-Host 'Dat khi: r2.env 4/4, Result=success cho ca 2 dich vu, co dong last_ok sao luu va last_ok khoi phuc.'
Write-Host 'Bao dieu phoi: da bat R2 staging + dan nguyen cac dong ket qua (khong co khoa trong do).'
