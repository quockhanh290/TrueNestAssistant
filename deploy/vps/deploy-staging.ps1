# Deploy mot commit da co tren GitHub main len ban thu (staging) tren VPS, bang MOT lenh.
#   .\deploy\vps\deploy-staging.ps1            -> commit moi nhat cua origin/main
#   .\deploy\vps\deploy-staging.ps1 <hash>     -> commit chi dinh (phai nam trong origin/main)
# Cac buoc: kiem commit da push -> dong goi phan VPS chua co (git bundle) -> scp -> VPS git fetch vao
# nhanh main-vps -> cai lai /opt/truenest/bin/deploy.sh neu ban trong repo khac -> cai lai unit/registry neu khac
# -> deploy.sh <hash> staging
# (commit da co san tren VPS, vd lui ban ve commit cu: bo qua bundle/scp/fetch, giu nguyen main-vps)
# -> cho 20 giay -> in trang thai 4 unit, health, so dong loi trong log.
# Chua co deploy key GitHub tren VPS nen phai chep bundle; co key thi thay buoc bundle+scp bang git fetch.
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
if (-not $Commit) { $Commit = "origin/main" }
$full = (Invoke-Git rev-parse --verify "$Commit^{commit}").Trim()
& git.exe -C $Repo merge-base --is-ancestor $full origin/main
if ($LASTEXITCODE -ne 0) { throw "Commit $full chua nam trong origin/main: push len GitHub truoc." }
$short = $full.Substring(0, 8)
Write-Host "    commit $short $((Invoke-Git log -1 --format=%s $full))"

Write-Host "==> VPS dang co gi" -ForegroundColor Cyan
$base = (Invoke-Vps "cd /opt/truenest/app && sudo -u truenest git rev-parse --verify -q main-vps || true").Trim()
Write-Host "    main-vps tren VPS = $(if ($base) { $base.Substring(0,8) } else { '(chua co)' })"

$haveBase = $false
if ($base) { & git.exe -C $Repo cat-file -e "$base^{commit}" 2>$null; $haveBase = ($LASTEXITCODE -eq 0) }
$onVps = $false  # commit dich da nam trong lich su main-vps tren VPS (bang hoac to tien) -> khong can goi lai
if ($haveBase) { & git.exe -C $Repo merge-base --is-ancestor $full $base 2>$null; $onVps = ($LASTEXITCODE -eq 0) }
if ($onVps) {
    Write-Host "    VPS da co commit nay (bang hoac to tien cua main-vps), bo qua buoc chep; KHONG lui main-vps"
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
}
if (-not $onVps) {
    $now = (Invoke-Vps "cd /opt/truenest/app && sudo -u truenest git rev-parse main-vps").Trim()
    if ($now -ne $full) { throw "main-vps tren VPS = $now, khong khop $full" }
}

Write-Host "==> deploy.sh tren VPS co khop repo khong" -ForegroundColor Cyan
Invoke-Vps ("cd /opt/truenest/app && a=`$(sudo -u truenest git show ${full}:deploy/vps/deploy.sh | sha256sum | cut -c1-64); " +
     "b=`$(sha256sum /opt/truenest/bin/deploy.sh | cut -c1-64); if [ `"`$a`" != `"`$b`" ]; then " +
     "sudo -u truenest git show ${full}:deploy/vps/deploy.sh > /tmp/deploy.sh.new && install -o root -g truenest -m 755 /tmp/deploy.sh.new /opt/truenest/bin/deploy.sh && rm -f /tmp/deploy.sh.new && echo '    da cai lai deploy.sh'; " +
     "else echo '    khop'; fi")

Write-Host "==> Unit/registry tren VPS co khop repo khong" -ForegroundColor Cyan
# git archive deploy/vps cua dung commit dich vao thu muc tam de so hash.
Invoke-Vps ("set -o pipefail; tmp=`$(mktemp -d /tmp/truenest-deploy-vps.XXXXXX) || exit; trap 'rm -rf `"`$tmp`"' EXIT; " +
     "sudo -u truenest git -C /opt/truenest/app archive ${full} deploy/vps | tar -x -C `"`$tmp`" || exit `$?; changed=0; " +
     "for src in `"`$tmp`"/deploy/vps/truenest*.service `"`$tmp`"/deploy/vps/truenest*.timer `"`$tmp`"/deploy/vps/truenest*.slice; do " +
     "[ -e `"`$src`" ] || continue; dst=/etc/systemd/system/`$(basename `"`$src`"); " +
     "if [ ! -f `"`$dst`" ] || [ `"`$(sha256sum `"`$src`" | cut -c1-64)`" != `"`$(sha256sum `"`$dst`" | cut -c1-64)`" ]; then changed=1; fi; done; " +
     "src=`"`$tmp/deploy/vps/registry.toml`"; dst=/etc/truenest/registry.toml; " +
     "if [ ! -f `"`$dst`" ] || [ `"`$(sha256sum `"`$src`" | cut -c1-64)`" != `"`$(sha256sum `"`$dst`" | cut -c1-64)`" ]; then changed=1; fi; " +
     # script chay bang root do install.sh cai vao /usr/local/sbin (03/12): lech cung cai lai
     "for pair in disk_guard.sh:truenest-disk-guard tunnel_staging_sync.sh:truenest-tunnel-staging-sync; do " +
     "src=`"`$tmp/deploy/vps/`${pair%%:*}`"; dst=/usr/local/sbin/`${pair#*:}; [ -e `"`$src`" ] || continue; " +
     "if [ ! -f `"`$dst`" ] || [ `"`$(sha256sum `"`$src`" | cut -c1-64)`" != `"`$(sha256sum `"`$dst`" | cut -c1-64)`" ]; then changed=1; fi; done; " +
     "if [ `"`$changed`" -eq 1 ]; then bash `$tmp/deploy/vps/install.sh --force-registry >/dev/null && echo '    da cai lai unit/registry'; " +
     "else echo '    unit/registry khop'; fi")

# Script kiem chay tu stdin (khong qua chuoi lenh) de PowerShell khong lam meo dau nhay; bo CR cua Windows.
$check = Join-Path $PSScriptRoot "staging_check.sh"
function Invoke-Check([string]$mode) {
    # Out-Host: in ra man hinh, KHONG lan vao gia tri tra ve (PowerShell tra ve moi dong output cua ham)
    # PowerShell 5.1 chen BOM UTF-8 khi day chu sang ssh -> dong #!/bin/bash bi chay nhu lenh; bo BOM phia VPS.
    Get-Content -Raw $check | & ssh.exe -i $Key -o BatchMode=yes $Vps "tr -d '\r' | sed '1s/^\xef\xbb\xbf//' | bash -s $mode" | Out-Host
    return $LASTEXITCODE
}
if ((Invoke-Check mark) -ne 0) { throw "khong ghi duoc moc log truoc deploy" }

Write-Host "==> deploy.sh $short staging" -ForegroundColor Cyan
# pipefail: deploy.sh hong thi ca lenh hong, khong bi tail nuot ma loi
Invoke-Vps "set -o pipefail; sudo -u truenest /opt/truenest/bin/deploy.sh $short staging 2>&1 | tail -8"

Write-Host "==> Kiem sau 20 giay (chi dem loi trong phan log ghi them sau deploy)" -ForegroundColor Cyan
Start-Sleep 20
$rc = Invoke-Check check
if ($rc -ne 0) { Write-Host "CO LOI trong log moi: xem cac dong tren. Lui ban: chay lai voi hash cu." -ForegroundColor Red; exit 1 }
Write-Host "Xong: staging chay $short" -ForegroundColor Green
