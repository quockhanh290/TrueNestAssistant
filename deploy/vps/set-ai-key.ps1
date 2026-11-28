# Dat khoa Anthropic (ANTHROPIC_API_KEY) cho staging hoac prod bang MOT lenh, khong in khoa (AIKEY 29/11/2026).
# Khanh chay tay tren Windows, o goc repo:
#   .\deploy\vps\set-ai-key.ps1                          (staging, hoi khoa bang o nhap an)
#   .\deploy\vps\set-ai-key.ps1 -Target prod
#   .\deploy\vps\set-ai-key.ps1 -FromFile D:\duong\dan\khoa.txt -AlsoWindows
# Lenh tu lam:
#  1. Lay khoa: o nhap an (dan khong hien chu) hoac doc dong dau cua tep -FromFile.
#  2. Tren VPS: sao luu /etc/truenest/<Target>.env, thay dong ANTHROPIC_API_KEY, giu 640 root:truenest.
#  3. Khoi dong lai cac dich vu dang bat cua dich do (web, bot moi gioi, bot khach, worker, cau) qua opsctl.
#  4. Goi GET https://api.anthropic.com/v1/models tu VPS, chi in ma HTTP va loai loi (khong in noi dung).
#  5. -AlsoWindows: ghi khoa vao D:\TrueNest\TrueNestAssistant\anthropic_key.txt (bot Windows doc khi start-all).
# AIWS 29/11: khoa khong gan workspace thi Anthropic doi header anthropic-workspace-id (400 neu thieu).
#   -WorkspaceId <ma>: ghi dong ANTHROPIC_WORKSPACE_ID= vao env (cung quyen), buoc kiem khoa gui kem header.
#   Khong truyen thi dung dong san co trong env tren VPS (neu co). Ma workspace khong phai bi mat, duoc in.
#   -AlsoWindows ghi them anthropic_workspace.txt (start-all.ps1 doc thanh ANTHROPIC_WORKSPACE_ID).
# Khoa di qua stdin cua ssh (va stdin cua curl -K -), khong nam tren dong lenh, ps, history hay log.
param(
    [ValidateSet('staging', 'prod')][string]$Target = 'staging',
    [string]$FromFile = '',
    [switch]$AlsoWindows,
    [string]$WindowsKeyFile = 'D:\TrueNest\TrueNestAssistant\anthropic_key.txt',
    [string]$WorkspaceId = '',
    [string]$WindowsWorkspaceFile = 'D:\TrueNest\TrueNestAssistant\anthropic_workspace.txt',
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

if ($FromFile) {
    if (-not (Test-Path -LiteralPath $FromFile)) { throw "Khong thay tep: $FromFile" }
    $key = ((Get-Content -LiteralPath $FromFile -Encoding UTF8 | Where-Object { $_.Trim() } | Select-Object -First 1) + '').Trim()
} else {
    $key = Read-SecretPlain 'Dan ANTHROPIC_API_KEY (sk-ant-...)'
}
if ($key -notmatch '^sk-ant-[A-Za-z0-9_\-]{20,}$') { throw 'Khoa trong hoac sai dang (phai bat dau sk-ant-, chi chu/so/-/_).' }

$WorkspaceId = $WorkspaceId.Trim()
if ($WorkspaceId -and $WorkspaceId -notmatch '^[A-Za-z0-9_\-]{3,100}$') { throw 'Ma workspace sai dang (chi chu/so/-/_).' }

if ($Target -eq 'prod') {
    $ok = Read-Host 'Dat khoa cho PROD va khoi dong lai dich vu prod? Go prod de tiep tuc'
    if ($ok.Trim() -ne 'prod') { throw 'Da huy.' }
}

$f = "/etc/truenest/$Target.env"
$remote = @"
set -eu
F=$f
test -f `$F || { echo "THIEU `$F"; exit 3; }
cp -p `$F `$F.bak-ai-`$(date +%Y%m%d-%H%M%S)
WS='$WorkspaceId'
tr -d '\r' | { read -r K
  [ -n "`$K" ] || { echo 'THIEU KHOA tren stdin'; exit 3; }
  sed -i -E '/^ANTHROPIC_API_KEY=/d' `$F
  printf 'ANTHROPIC_API_KEY=%s\n' "`$K" >> `$F
  chmod 640 `$F && chown root:truenest `$F
  if [ -n "`$WS" ]; then
    sed -i -E '/^ANTHROPIC_WORKSPACE_ID=/d' `$F
    printf 'ANTHROPIC_WORKSPACE_ID=%s\n' "`$WS" >> `$F
    chmod 640 `$F && chown root:truenest `$F
  else
    WS=`$(sed -n -E 's/^ANTHROPIC_WORKSPACE_ID=//p' `$F | tail -n 1 | tr -d '"[:space:]')
  fi
  echo "workspace=`$([ -n "`$WS" ] && echo "`$WS" || echo '(khong)')"
  echo "so_dong_khoa=`$(grep -cE '^ANTHROPIC_API_KEY=sk-ant-.+' `$F)"
  echo '== khoi dong lai dich vu $Target'
  OPS=/opt/truenest/bin/opsctl
  "`$OPS" _registry | while IFS=`$'\t' read -r n k u e _h _l; do
    [ "`$e" = "$Target" ] || continue
    case "`$k" in web|broker|renter|worker|connector) ;; *) continue;; esac
    if systemctl is-active --quiet "`$u" || systemctl is-enabled --quiet "`$u"; then
      "`$OPS" restart "`$n" </dev/null >/dev/null 2>&1 || echo "`$n: restart LOI"
      echo "`$n: `$(systemctl is-active "`$u" 2>/dev/null || true)"
    fi
  done
  echo '== kiem khoa: GET /v1/models tu VPS'
  T=`$(mktemp); trap 'rm -f "`$T"' EXIT
  set -- -H 'anthropic-version: 2023-06-01'
  [ -z "`$WS" ] || set -- "`$@" -H "anthropic-workspace-id: `$WS"
  CODE=`$(printf 'header = "x-api-key: %s"\n' "`$K" | curl -s -m 20 -o "`$T" -w '%{http_code}' -K - \
    "`$@" https://api.anthropic.com/v1/models || echo 000)
  KIND=`$(python3 -c 'import json,sys
try: d=json.load(open(sys.argv[1]))
except Exception: d={}
e=d.get("error") if isinstance(d,dict) else None
t=e.get("type") if isinstance(e,dict) else None
print(t if isinstance(t,str) and t.replace("_","").isalpha() else "-")' "`$T" 2>/dev/null || echo -)
  echo "http=`$CODE loai_loi=`$KIND"
  [ "`$CODE" = 200 ] || exit 4
}
"@ -replace "`r", ''

# PowerShell 5.1 khong thoat dau " khi truyen doi so cho lenh ngoai: script (khong chua khoa) di dang base64,
# khoa di rieng qua stdin.
$b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($remote))
$runner = "echo $b64 | base64 -d > /tmp/set-ai-key.sh && bash /tmp/set-ai-key.sh; rc=`$?; rm -f /tmp/set-ai-key.sh; exit `$rc"
"$key`n" | ssh -T -i $KeyFile $VpsHost $runner
$rc = $LASTEXITCODE

if ($rc -eq 0 -and $AlsoWindows) {
    [IO.File]::WriteAllText($WindowsKeyFile, $key, (New-Object Text.ASCIIEncoding))
    Write-Host "Da ghi khoa vao $WindowsKeyFile. Chay .\start-all.ps1 de bot Windows doc khoa moi."
    if ($WorkspaceId) {
        [IO.File]::WriteAllText($WindowsWorkspaceFile, $WorkspaceId, (New-Object Text.ASCIIEncoding))
        Write-Host "Da ghi ma workspace vao $WindowsWorkspaceFile."
    }
}
$key = $null
if ($rc -eq 4) { throw 'Khoa da ghi va dich vu da khoi dong lai, nhung Anthropic KHONG nhan khoa (xem http= va loai_loi= o tren). Tep Windows khong doi.' }
if ($rc -ne 0) { throw "ssh loi (ma $rc). Tep env da sao luu thanh $f.bak-ai-*; doc cac dong tren." }
Write-Host ''
Write-Host 'Dat khi: so_dong_khoa=1, moi dich vu "active", http=200 loai_loi=-.'
Write-Host 'Bao dieu phoi: da dat khoa AI + dan nguyen cac dong ket qua (khong co khoa trong do).'
