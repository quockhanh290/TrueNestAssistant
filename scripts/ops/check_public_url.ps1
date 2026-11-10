# Chi doc: kiem tra URL cong khai cua mini app TrueNest. Khong dung, khong khoi dong tien trinh nao.
# Usage: .\scripts\ops\check_public_url.ps1
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$urlFile = Join-Path $repo "webapp_url.txt"
if ($env:WEBAPP_URL) { $url = $env:WEBAPP_URL.Trim(); $src = "bien moi truong WEBAPP_URL" }
elseif (Test-Path $urlFile) { $url = (Get-Content $urlFile -Raw).Trim(); $src = "webapp_url.txt" }
else { $url = ""; $src = "khong co (start-all.ps1 se dung URL mac dinh cung trong ma)" }
Write-Host "WEBAPP_URL: $url  [nguon: $src]"

Write-Host "`nTien trinh cloudflared:"
$procs = @(Get-CimInstance Win32_Process -Filter "Name LIKE 'cloudflared%'")
if ($procs.Count -eq 0) { Write-Host "  (khong co)" }
foreach ($p in $procs) {
    $cmd = [string]$p.CommandLine
    $cmd = $cmd -replace '(?i)(--token(=|\s+))\S+', '$1***'
    $cmd = $cmd -replace '\beyJ[A-Za-z0-9_\-=]{20,}', '***'
    $kind = if ($cmd -match 'tunnel\s+--url') { "quick tunnel (tam)" } elseif ($cmd -match 'tunnel.*run|service') { "tunnel co ten" } else { "khac" }
    Write-Host ("  PID {0} [{1}] {2}" -f $p.ProcessId, $kind, $cmd)
}
$svc = Get-Service cloudflared -ErrorAction SilentlyContinue
if ($svc) { Write-Host "Dich vu Windows cloudflared: $($svc.Status)" } else { Write-Host "Dich vu Windows cloudflared: chua cai" }

if ($url) {
    $target = $url.TrimEnd('/') + "/v2/"
    Write-Host "`nGET $target"
    try {
        $r = Invoke-WebRequest -Uri $target -UseBasicParsing -TimeoutSec 15
        Write-Host "Ma trang thai: $($r.StatusCode)"
    } catch {
        $resp = $_.Exception.Response
        if ($resp) { Write-Host "Ma trang thai: $([int]$resp.StatusCode)" }
        else { Write-Host "Khong ket noi duoc: $($_.Exception.Message)" }
    }
}
