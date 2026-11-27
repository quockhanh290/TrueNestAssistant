# Ghi 4 khoa cau WhatsApp vao /etc/truenest/<env>.env tren VPS ma khong in khoa ra man hinh.
# Khanh chay tay tren Windows:  .\deploy\vps\set-wa-keys.ps1
# - Hoi an WA_ACCESS_TOKEN va WA_APP_SECRET (go/dan khong hien chu).
# - Tu tao WA_VERIFY_TOKEN ngau nhien, chep vao clipboard de dan o trang Webhook cua Meta (buoc 8).
# - Khoa di qua stdin cua ssh, khong nam tren dong lenh, khong ghi tep tam.
# - Sao luu tep env truoc khi sua; chi in so dem dong, khong in gia tri.
param(
    [string]$EnvName = 'staging',
    [string]$PhoneNumberId = '1361596393714583',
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

if ($PhoneNumberId -notmatch '^\d{10,20}$') { throw "PhoneNumberId phai la day so: $PhoneNumberId" }
$token = Read-SecretPlain 'Dan WA_ACCESS_TOKEN (system user, Never)'
$secret = Read-SecretPlain 'Dan WA_APP_SECRET (App settings > Basic)'
if ($token -notmatch '^[A-Za-z0-9_\-\.]{50,}$') { throw 'Token trong hoac sai dang (can >= 50 ky tu chu/so).' }
if ($secret -notmatch '^[0-9a-fA-F]{32}$') { throw 'App Secret phai la 32 ky tu hex.' }

$bytes = New-Object byte[] 24
[Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
$verify = -join ($bytes | ForEach-Object { $_.ToString('x2') })

$f = "/etc/truenest/$EnvName.env"
$remote = @"
set -eu
test -f $f
cp -p $f $f.bak-wa-`$(date +%Y%m%d-%H%M%S)
tr -d '\r' | { read -r A; read -r S; read -r V; read -r P
  sed -i -E '/^WA_(ACCESS_TOKEN|APP_SECRET|VERIFY_TOKEN|PHONE_NUMBER_ID)=/d' $f
  printf 'WA_ACCESS_TOKEN=%s\nWA_APP_SECRET=%s\nWA_VERIFY_TOKEN=%s\nWA_PHONE_NUMBER_ID=%s\n' "`$A" "`$S" "`$V" "`$P" >> $f; }
chmod 640 $f && chown root:truenest $f
echo "so_dong_du_4_khoa=`$(grep -cE '^WA_(ACCESS_TOKEN|PHONE_NUMBER_ID|VERIFY_TOKEN|APP_SECRET)=.+' $f)"
echo "so_dong_token=`$(grep -cE '^WA_ACCESS_TOKEN=' $f)"
"@ -replace "`r", ''

# PowerShell 5.1 khong thoat dau " khi truyen doi so cho lenh ngoai, nen gui script dang base64
# (script khong chua khoa); khoa di rieng qua stdin.
$b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($remote))
$runner = "echo $b64 | base64 -d > /tmp/set-wa-keys.sh && bash /tmp/set-wa-keys.sh; rc=`$?; rm -f /tmp/set-wa-keys.sh; exit `$rc"
$payload = "$token`n$secret`n$verify`n$PhoneNumberId`n"
$payload | ssh -T -i $KeyFile $VpsHost $runner
if ($LASTEXITCODE -ne 0) { throw "ssh loi (ma $LASTEXITCODE). Tep env da sao luu, chua chac da ghi." }
$token = $null; $secret = $null

Set-Clipboard -Value $verify
Write-Host ''
Write-Host 'Xong. Phai thay so_dong_du_4_khoa=4 va so_dong_token=1 o tren.'
Write-Host 'WA_VERIFY_TOKEN da nam trong clipboard: dan vao o Verify token o trang Webhook cua Meta (buoc 8).'
Write-Host "Can lay lai sau: ssh -i $KeyFile $VpsHost `"grep ^WA_VERIFY_TOKEN= $f`""
Write-Host 'Bao dieu phoi dung cau: da ghi 4 khoa.'
