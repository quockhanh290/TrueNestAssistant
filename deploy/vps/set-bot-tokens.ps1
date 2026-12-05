# Dat token 2 bot (moi gioi + khach) vao /etc/truenest/<Target>.env bang MOT lenh, khong in token (PRODPREP 05/12/2026).
# Khanh chay tay tren Windows, o goc repo:
#   .\deploy\vps\set-bot-tokens.ps1                  (prod, hoi 2 token bang o nhap an)
# Lenh tu lam:
#  1. Hoi an TELEGRAM_BOT_TOKEN (bot moi gioi) va RENTER_BOT_TOKEN (bot khach); kiem dang <so>:<chuoi>, hai token phai khac nhau.
#  2. Tren VPS: sao luu <Target>.env (.bak-tokens-*), thay 2 dong token, giu 640 root:truenest.
#  3. Goi getMe cho tung token tu VPS (token qua curl -K -, khong nam tren dong lenh), CHI in id + username,
#     ghi BOT_USERNAME va RENTER_BOT_USERNAME (khong phai bi mat).
#  4. KHONG start/restart dich vu nao. getMe khong tranh tin voi bot Windows dang chay cung token.
# Token di qua stdin cua ssh: khong nam tren dong lenh, ps, history hay log.
param(
    [ValidateSet('staging', 'prod')][string]$Target = 'prod',
    [string]$VpsHost = 'root@103.82.26.218',
    [string]$KeyFile = "$HOME\.ssh\id_ed25519_vps"
)
$ErrorActionPreference = 'Stop'

function Read-SecretPlain([string]$label) {
    $sec = Read-Host -AsSecureString $label
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr).Trim() }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}

$broker = Read-SecretPlain 'Dan token bot MOI GIOI (TELEGRAM_BOT_TOKEN, dang 123456:ABC...)'
$renter = Read-SecretPlain 'Dan token bot KHACH (RENTER_BOT_TOKEN)'
foreach ($t in @($broker, $renter)) {
    if ($t -notmatch '^[0-9]{5,15}:[A-Za-z0-9_\-]{30,}$') { $broker = $null; $renter = $null; throw 'Token trong hoac sai dang (phai la <so>:<chuoi>, lay tu BotFather).' }
}
if ($broker -eq $renter) { $broker = $null; $renter = $null; throw 'Hai token giong nhau: bot khach phai la bot khac bot moi gioi.' }
$ok = Read-Host "Ghi 2 token vao $Target.env tren VPS? Go $Target de tiep tuc"
if ($ok.Trim() -ne $Target) { $broker = $null; $renter = $null; throw 'Da huy.' }

$f = "/etc/truenest/$Target.env"
$remote = @"
set -eu
F=$f
test -f `$F || { echo "THIEU `$F"; exit 3; }
cp -p `$F `$F.bak-tokens-`$(date +%Y%m%d-%H%M%S)
tr -d '\r' | { read -r B; read -r R
  [ -n "`$B" ] && [ -n "`$R" ] || { echo 'THIEU token tren stdin'; exit 3; }
  getme() { printf 'url = "https://api.telegram.org/bot%s/getMe"\n' "`$1" | curl -s -m 20 -K - | python3 -c 'import json,sys
try: d=json.load(sys.stdin)
except Exception: d={}
r=d.get("result") or {}
u=r.get("username","")
print("%s %s" % (r.get("id","-"), u if u.replace("_","").isalnum() else "-") if d.get("ok") else "LOI -")'; }
  set -- `$(getme "`$B"); BID=`$1; BUSER=`$2
  set -- `$(getme "`$R"); RID=`$1; RUSER=`$2
  echo "bot_moi_gioi: id=`$BID username=`$BUSER"
  echo "bot_khach:    id=`$RID username=`$RUSER"
  [ "`$BID" != LOI ] && [ "`$RID" != LOI ] || { echo 'Telegram KHONG nhan token (getMe loi): khong ghi gi'; exit 4; }
  sed -i -E '/^(TELEGRAM_BOT_TOKEN|RENTER_BOT_TOKEN|BOT_USERNAME|RENTER_BOT_USERNAME)=/d' `$F
  printf 'TELEGRAM_BOT_TOKEN=%s\nRENTER_BOT_TOKEN=%s\nBOT_USERNAME=%s\nRENTER_BOT_USERNAME=%s\n' "`$B" "`$R" "`$BUSER" "`$RUSER" >> `$F
  chmod 640 `$F && chown root:truenest `$F
  echo "so_dong_token=`$(grep -cE '^(TELEGRAM_BOT_TOKEN|RENTER_BOT_TOKEN)=[0-9]+:.+' `$F) (dung: 2)"
  for u in bot renter web; do echo "truenest-`$u@${Target}: `$(systemctl is-enabled truenest-`$u@${Target} 2>/dev/null || true) `$(systemctl is-active truenest-`$u@${Target} 2>/dev/null || true) (lenh nay khong start gi)"; done
}
"@ -replace "`r", ''

$b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($remote))
$runner = "echo $b64 | base64 -d > /tmp/set-bot-tokens.sh && bash /tmp/set-bot-tokens.sh; rc=`$?; rm -f /tmp/set-bot-tokens.sh; exit `$rc"
"$broker`n$renter`n" | ssh -T -i $KeyFile $VpsHost $runner
$rc = $LASTEXITCODE
$broker = $null; $renter = $null
if ($rc -ne 0) { throw "Chua xong (ma $rc). Doc cac dong tren; tep env da sao luu thanh $f.bak-tokens-*." }
Write-Host ''
Write-Host 'Dat khi: 2 dong id/username dung 2 bot dang chay tren Windows, so_dong_token=2.'
Write-Host 'Bao dieu phoi: dan nguyen cac dong ket qua (khong co token trong do).'
