# EDGERETRY: deploy Cloudflare Worker thu lai o bien. Khanh chay tren Windows, trong thu muc nay.
#   $env:CLOUDFLARE_API_TOKEN = '<token>'   (chi trong phien PowerShell nay; script KHONG in, KHONG luu token)
#   .\deploy.ps1            # test Node + deploy
#   .\deploy.ps1 -Check     # chi test Node + `wrangler deploy --dry-run`, khong dung Cloudflare
# Token can quyen: Workers Scripts:Edit + Workers Routes:Edit (zone truenest.vn).
param([switch]$Check)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
node --test worker.test.mjs
if ($LASTEXITCODE -ne 0) { throw 'Test Node cua Worker do. Khong deploy.' }
if ($Check) {
    npx --yes wrangler@3 deploy --dry-run
    exit $LASTEXITCODE
}
if (-not $env:CLOUDFLARE_API_TOKEN) { throw 'Thieu bien moi truong CLOUDFLARE_API_TOKEN (dan token vao bien cua phien, khong vao tep).' }
npx --yes wrangler@3 deploy
if ($LASTEXITCODE -ne 0) { throw 'wrangler deploy loi.' }
Write-Host 'Xong. Kiem: curl -sI https://staging.truenest.vn/api/health   (phai co header X-Edge-Retry: 0)'
