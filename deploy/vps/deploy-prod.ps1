# Deploy ban THAT (prod) tren VPS bang MOT lenh (PRODPREP 05/12/2026). Mau: deploy-staging.ps1.
#   .\deploy\vps\deploy-prod.ps1            -> commit ma STAGING dang chay (readlink current/staging), KHONG phai origin/main moi nhat
#   .\deploy\vps\deploy-prod.ps1 <hash>     -> commit chi dinh (phai nam trong origin/main; lui ban: hash cu)
# Bat buoc go "prod" de xac nhan. Cac buoc: kiem commit -> chep bundle neu VPS chua co -> cai lai deploy.sh/unit neu lech
# -> deploy.sh <hash> prod -> cho 20 giay -> in 4 unit prod, health 18080, so dong loi moi trong log prod.
# deploy.sh chi dong toi don vi prod DANG CHAY hoac DA ENABLE: truoc cat chuyen (chua enable gi) lenh nay chi migrate DB
# + doi current/prod, khong start bot nao (an toan khi bot Windows con dung cung token).
# KHONG in noi dung tep env, KHONG dong vao token.
param([string]$Commit = "")

$ErrorActionPreference = "Continue"  # PS 5.1: stderr cua git/ssh khong duoc lam dung script; loi kiem bang $LASTEXITCODE
$Vps = "root@103.82.26.218"
$Key = Join-Path $HOME ".ssh\id_ed25519_vps"
$Repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
function Invoke-Vps([string]$cmd) { & ssh.exe -i $Key -o BatchMode=yes $Vps $cmd; if ($LASTEXITCODE -ne 0) { throw "ssh loi ($LASTEXITCODE): $cmd" } }
function Invoke-Git { & git.exe -C $Repo @args; if ($LASTEXITCODE -ne 0) { throw "git loi: $args" } }

Write-Host "==> Lay origin/main" -ForegroundColor Cyan
Invoke-Git fetch -q origin main
if (-not $Commit) {
    $rel = (Invoke-Vps "readlink /opt/truenest/app/current/staging || true").Trim()
    if ($rel -notmatch '([0-9a-f]{12})$') { throw "Khong doc duoc ban staging dang chay ($rel). Truyen hash: deploy-prod.ps1 <hash>" }
    $Commit = $Matches[1]
    Write-Host "    mac dinh = ban staging dang chay: $Commit"
}
$full = (Invoke-Git rev-parse --verify "$Commit^{commit}").Trim()
& git.exe -C $Repo merge-base --is-ancestor $full origin/main
if ($LASTEXITCODE -ne 0) { throw "Commit $full chua nam trong origin/main: push len GitHub truoc." }
$short = $full.Substring(0, 8)
$head = (Invoke-Git rev-parse origin/main).Trim()
Write-Host "    commit $short $((Invoke-Git log -1 --format=%s $full))"
if ($head -ne $full) { Write-Host "    (origin/main moi hon: $($head.Substring(0,8)); prod chi chay ban da qua staging)" -ForegroundColor Yellow }

$ok = Read-Host "Deploy $short len PROD? Go prod de tiep tuc"
if ($ok.Trim() -ne 'prod') { throw 'Da huy.' }

Write-Host "==> VPS dang co gi" -ForegroundColor Cyan
$base = (Invoke-Vps "cd /opt/truenest/app && sudo -u truenest git rev-parse --verify -q main-vps || true").Trim()
Write-Host "    main-vps tren VPS = $(if ($base) { $base.Substring(0,8) } else { '(chua co)' })"
$prev = (Invoke-Vps "readlink /opt/truenest/app/current/prod || true").Trim()
Write-Host "    prod dang tro toi = $(if ($prev) { $prev } else { '(chua co)' })"

$haveBase = $false
if ($base) { & git.exe -C $Repo cat-file -e "$base^{commit}" 2>$null; $haveBase = ($LASTEXITCODE -eq 0) }
$onVps = $false
if ($haveBase) { & git.exe -C $Repo merge-base --is-ancestor $full $base 2>$null; $onVps = ($LASTEXITCODE -eq 0) }
if ($onVps) {
    Write-Host "    VPS da co commit nay, bo qua buoc chep; KHONG lui main-vps"
} else {
    $bundle = Join-Path $env:TEMP "truenest-deploy-$short.bundle"
    Invoke-Git update-ref refs/deploy/tmp $full
    try {
        if ($haveBase) { Invoke-Git bundle create -q $bundle refs/deploy/tmp "^$base" }
        else { Invoke-Git bundle create -q $bundle refs/deploy/tmp }
    } finally { & git.exe -C $Repo update-ref -d refs/deploy/tmp }
    Write-Host "==> Chep bundle ($([math]::Round((Get-Item $bundle).Length/1KB)) KB)" -ForegroundColor Cyan
    & scp.exe -q -i $Key $bundle "${Vps}:/tmp/truenest-deploy.bundle"; if ($LASTEXITCODE -ne 0) { throw "scp loi" }
    Remove-Item $bundle
    Invoke-Vps "chmod 644 /tmp/truenest-deploy.bundle && cd /opt/truenest/app && sudo -u truenest git fetch -q /tmp/truenest-deploy.bundle refs/deploy/tmp:refs/heads/main-vps -f; rc=`$?; rm -f /tmp/truenest-deploy.bundle; exit `$rc"
    $now = (Invoke-Vps "cd /opt/truenest/app && sudo -u truenest git rev-parse main-vps").Trim()
    if ($now -ne $full) { throw "main-vps tren VPS = $now, khong khop $full" }
}

Write-Host "==> deploy.sh tren VPS co khop repo khong" -ForegroundColor Cyan
Invoke-Vps ("cd /opt/truenest/app && a=`$(sudo -u truenest git show ${full}:deploy/vps/deploy.sh | sha256sum | cut -c1-64); " +
     "b=`$(sha256sum /opt/truenest/bin/deploy.sh | cut -c1-64); if [ `"`$a`" != `"`$b`" ]; then " +
     "sudo -u truenest git show ${full}:deploy/vps/deploy.sh > /tmp/deploy.sh.new && install -o root -g truenest -m 755 /tmp/deploy.sh.new /opt/truenest/bin/deploy.sh && rm -f /tmp/deploy.sh.new && echo '    da cai lai deploy.sh'; " +
     "else echo '    khop'; fi")

Write-Host "==> Unit/registry tren VPS co khop repo khong" -ForegroundColor Cyan
# Giong deploy-staging.ps1. Drop-in cua cutover-prod.sh (/etc/systemd/system/<unit>.d/) khong bi install.sh dong toi.
Invoke-Vps ("set -o pipefail; tmp=`$(mktemp -d /tmp/truenest-deploy-vps.XXXXXX) || exit; trap 'rm -rf `"`$tmp`"' EXIT; " +
     "sudo -u truenest git -C /opt/truenest/app archive ${full} deploy/vps | tar -x -C `"`$tmp`" || exit `$?; changed=0; " +
     "for src in `"`$tmp`"/deploy/vps/truenest*.service `"`$tmp`"/deploy/vps/truenest*.timer `"`$tmp`"/deploy/vps/truenest*.slice; do " +
     "[ -e `"`$src`" ] || continue; dst=/etc/systemd/system/`$(basename `"`$src`"); " +
     "if [ ! -f `"`$dst`" ] || [ `"`$(sha256sum `"`$src`" | cut -c1-64)`" != `"`$(sha256sum `"`$dst`" | cut -c1-64)`" ]; then changed=1; fi; done; " +
     "src=`"`$tmp/deploy/vps/registry.toml`"; dst=/etc/truenest/registry.toml; " +
     "if [ ! -f `"`$dst`" ] || [ `"`$(sha256sum `"`$src`" | cut -c1-64)`" != `"`$(sha256sum `"`$dst`" | cut -c1-64)`" ]; then changed=1; fi; " +
     "for pair in disk_guard.sh:truenest-disk-guard tunnel_staging_sync.sh:truenest-tunnel-staging-sync; do " +
     "src=`"`$tmp/deploy/vps/`${pair%%:*}`"; dst=/usr/local/sbin/`${pair#*:}; [ -e `"`$src`" ] || continue; " +
     "if [ ! -f `"`$dst`" ] || [ `"`$(sha256sum `"`$src`" | cut -c1-64)`" != `"`$(sha256sum `"`$dst`" | cut -c1-64)`" ]; then changed=1; fi; done; " +
     "if [ `"`$changed`" -eq 1 ]; then bash `$tmp/deploy/vps/install.sh --force-registry >/dev/null && echo '    da cai lai unit/registry'; " +
     "else echo '    unit/registry khop'; fi")

$check = Join-Path $PSScriptRoot "staging_check.sh"
function Invoke-Check([string]$mode) {
    Get-Content -Raw $check | & ssh.exe -i $Key -o BatchMode=yes $Vps "tr -d '\r' | sed '1s/^\xef\xbb\xbf//' | bash -s $mode prod" | Out-Host
    return $LASTEXITCODE
}
if ((Invoke-Check mark) -ne 0) { throw "khong ghi duoc moc log truoc deploy" }

Write-Host "==> deploy.sh $short prod" -ForegroundColor Cyan
Invoke-Vps "set -o pipefail; sudo -u truenest /opt/truenest/bin/deploy.sh $short prod 2>&1 | tail -10"

Write-Host "==> Kiem sau 20 giay (chi dem loi trong phan log ghi them sau deploy)" -ForegroundColor Cyan
Start-Sleep 20
$rc = Invoke-Check check
if ($rc -ne 0) { Write-Host "CO LOI trong log moi: xem cac dong tren. Lui ban: .\deploy\vps\deploy-prod.ps1 <hash cu>." -ForegroundColor Red; exit 1 }
Write-Host "Xong: prod chay $short (truoc do: $(if ($prev) { $prev } else { 'chua co' }))" -ForegroundColor Green
