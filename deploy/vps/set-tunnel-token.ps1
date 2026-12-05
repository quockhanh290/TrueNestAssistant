# Ghi token duong ham Cloudflare co ten (truenest-staging) len VPS ma khong in token ra man hinh, roi bat duong ham.
# Khanh chay tay tren Windows:  .\deploy\vps\set-tunnel-token.ps1
# - Hoi an: dan token HOAC ca dong lenh Cloudflare dua ("cloudflared service install eyJ..."); script tu tach token.
# - Kiem dang token (base64 JSON co a/t/s) tai may, khong gui di neu sai.
# - Token di qua stdin cua ssh, khong nam tren dong lenh, khong ghi tep tam o Windows.
# - Tren VPS: ghi /etc/truenest/cloudflared-<env>.token (640 root:truenest), bat truenest-tunnel-named-<env>,
#   cho https://<ten mien>/api/health tra 200. KHONG doi WEBAPP_URL (viec cua staging_domain_cutover.sh).
param(
    [string]$EnvName = 'staging',
    [string]$Domain = 'staging.truenest.vn',
    [string]$VpsHost = 'root@103.82.26.218',
    [string]$KeyFile = "$HOME\.ssh\id_ed25519_vps"
)
$ErrorActionPreference = 'Stop'
if ($EnvName -notmatch '^[a-z]+$') { throw "EnvName sai: $EnvName" }
if ($Domain -notmatch '^[a-z0-9.-]+$') { throw "Domain sai: $Domain" }

function Read-SecretPlain([string]$label) {
    $sec = Read-Host -AsSecureString $label
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr).Trim() }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}

$raw = Read-SecretPlain 'Dan token duong ham (hoac ca dong lenh cloudflared ... eyJ...)'
$m = [regex]::Matches($raw, 'eyJ[A-Za-z0-9+/=_\-]{40,}')
if ($m.Count -lt 1) { throw 'Khong thay token (chuoi bat dau bang eyJ). Chep lai o trang Tunnels > Configure > Install connector.' }
$token = $m[$m.Count - 1].Value
$raw = $null
try {
    $b = $token.Replace('-', '+').Replace('_', '/')
    while ($b.Length % 4) { $b += '=' }
    $json = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($b)) | ConvertFrom-Json
    if (-not ($json.a -and $json.t -and $json.s)) { throw 'thieu truong' }
    $json = $null
} catch { throw 'Token sai dang (khong phai token duong ham Cloudflare). Chep lai tu trang Tunnels.' }

$unit = "truenest-tunnel-named-$EnvName"
$f = "/etc/truenest/cloudflared-$EnvName.token"
$remote = @"
set -u
test -f /etc/systemd/system/$unit.service || { echo "LOI: chua co unit $unit tren VPS (chua deploy commit STAGING-DOMAIN). Bao dieu phoi."; exit 3; }
umask 027
tr -d '\r\n' > $f.new
test -s $f.new || { rm -f $f.new; echo 'LOI: token rong'; exit 4; }
chown root:truenest $f.new && chmod 640 $f.new && mv -f $f.new $f
echo "tep_token=`$(stat -c '%a %U:%G' $f) so_byte=`$(stat -c %s $f)"
systemctl daemon-reload
systemctl enable $unit >/dev/null 2>&1
systemctl restart $unit
code=000
for i in `$(seq 1 30); do
  code=`$(curl -s -o /dev/null -m 10 -w '%{http_code}' https://$Domain/api/health || true)
  [ "`$code" = 200 ] && break; sleep 3
done
echo "duong_ham=`$(systemctl is-active $unit) health_ten_mien=`$code"
wa=`$(curl -s -o /dev/null -m 10 -w '%{http_code}' https://$Domain/wa-webhook || true)
echo "wa_webhook_qua_ten_mien=`$wa (403 = da toi cau WhatsApp, dung)"
# PRODPREP 05/12: ham khac staging duoc lap truoc khi web chay -> 502 (ham noi, goc chua chay) cung la xong.
[ "`$code" = 200 ] || { [ "$EnvName" != staging ] && [ "`$code" = 502 ]; }
"@ -replace "`r", ''

$b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($remote))
$runner = "echo $b64 | base64 -d > /tmp/set-tunnel-token.sh && bash /tmp/set-tunnel-token.sh; rc=`$?; rm -f /tmp/set-tunnel-token.sh; exit `$rc"
"$token`n" | ssh -T -i $KeyFile $VpsHost $runner
$rc = $LASTEXITCODE
$token = $null
Write-Host ''
if ($rc -eq 0) {
    Write-Host "Xong: duong ham co ten dang chay, https://$Domain/api/health tra 200 (hoac 502 voi ham prod khi web@prod chua chay)."
    Write-Host 'Mini app VAN dang dung dia chi cu cho toi khi dieu phoi chay staging_domain_cutover.sh --apply.'
    Write-Host 'Bao dieu phoi dung cau: da ghi token, health 200.'
} else {
    Write-Host "Chua xong (ma $rc). Doc cac dong in o tren:"
    Write-Host ' - health_ten_mien=530/1033: token dung nhung ham chua noi, cho 1 phut roi chay lai script.'
    Write-Host " - health_ten_mien=404: chua them Public Hostname $Domain trong Zero Trust."
    Write-Host ' - ma 3: chua deploy commit co unit, bao dieu phoi.'
    exit $rc
}
