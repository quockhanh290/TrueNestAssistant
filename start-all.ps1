# TrueNest: start webapp + bot in one command
# Usage: .\start-all.ps1
# Token doc 1 lan: tao file token.txt cung folder, paste token vao (file nay ko push len GitHub)
# Chay lai bao nhieu lan cung chi con dung 1 bot + 1 webapp: ban cu bi tat truoc khi bat ban moi.

$tokenFile = Join-Path $PSScriptRoot "token.txt"
if (Test-Path $tokenFile) {
    $env:TELEGRAM_BOT_TOKEN = (Get-Content $tokenFile -Raw).Trim()
}
$renterTokenFile = Join-Path $PSScriptRoot "renter_token.txt"
$renterToken = ""
if (Test-Path $renterTokenFile) {
    $renterToken = (Get-Content $renterTokenFile -Raw).Trim()
    $env:RENTER_BOT_TOKEN = $renterToken
} else {
    Write-Host "Chua co renter_token.txt; tiep tuc ma khong bat renter bot." -ForegroundColor Yellow
}
$anthropicKeyFile = Join-Path $PSScriptRoot "anthropic_key.txt"
if (Test-Path $anthropicKeyFile) {
    $anthropicKeyRaw = Get-Content $anthropicKeyFile -Raw
    if ($null -ne $anthropicKeyRaw -and -not [string]::IsNullOrWhiteSpace($anthropicKeyRaw)) {
        $env:ANTHROPIC_API_KEY = $anthropicKeyRaw.Trim()
    }
}
$anthropicWorkspaceFile = Join-Path $PSScriptRoot "anthropic_workspace.txt"
if (Test-Path $anthropicWorkspaceFile) {
    $anthropicWorkspaceRaw = Get-Content $anthropicWorkspaceFile -Raw
    if ($null -ne $anthropicWorkspaceRaw -and -not [string]::IsNullOrWhiteSpace($anthropicWorkspaceRaw)) {
        $env:ANTHROPIC_WORKSPACE_ID = $anthropicWorkspaceRaw.Trim()
    }
}
$googleEnvFile = Join-Path $PSScriptRoot ".env"
if (Test-Path $googleEnvFile) {
    foreach ($googleEnvLine in Get-Content -LiteralPath $googleEnvFile -Encoding UTF8) {
        $googleEnvLine = $googleEnvLine.Trim()
        if (-not $googleEnvLine -or $googleEnvLine.StartsWith("#") -or -not $googleEnvLine.Contains("=")) {
            continue
        }
        $googleEnvName, $googleEnvValue = $googleEnvLine.Split("=", 2)
        $googleEnvName = $googleEnvName.Trim()
        $googleEnvValue = $googleEnvValue.Trim()
        if ($googleEnvValue.Length -ge 2 -and
            (($googleEnvValue.StartsWith('"') -and $googleEnvValue.EndsWith('"')) -or
             ($googleEnvValue.StartsWith("'") -and $googleEnvValue.EndsWith("'")))) {
            $googleEnvValue = $googleEnvValue.Substring(1, $googleEnvValue.Length - 2)
        }
        if ($googleEnvName -eq "GOOGLE_MAPS_KEY") {
            $env:GOOGLE_MAPS_KEY = $googleEnvValue
        } elseif ($googleEnvName -eq "GOOGLE_MAPS_SIGNING_SECRET") {
            $env:GOOGLE_MAPS_SIGNING_SECRET = $googleEnvValue
        }
    }
}
if ($env:GOOGLE_MAPS_KEY -and $env:GOOGLE_MAPS_SIGNING_SECRET) {
    Write-Host "Ban do Google: bat"
} else {
    Write-Host "Ban do Google: tat (thieu GOOGLE_MAPS_KEY / GOOGLE_MAPS_SIGNING_SECRET trong .env)" -ForegroundColor Yellow
}
if (-not $env:TELEGRAM_BOT_TOKEN) {
    Write-Host "Chua co token! Tao file token.txt va paste token vao." -ForegroundColor Red
    exit 1
}

function Set-TrueNestWebAppUrl {
    param([Parameter(Mandatory)][string]$UrlFile)

    if (-not (Test-Path -LiteralPath $UrlFile -PathType Leaf)) {
        Write-Host "Loi: Khong tim thay webapp_url.txt; hay dat mot URL HTTPS hop le truoc khi khoi dong." -ForegroundColor Red
        return $false
    }

    $rawUrl = Get-Content -LiteralPath $UrlFile -Raw
    $url = if ($null -eq $rawUrl) { "" } else { $rawUrl.Trim() }
    $uri = $null
    if ([string]::IsNullOrWhiteSpace($url) -or
        -not [Uri]::TryCreate($url, [UriKind]::Absolute, [ref]$uri) -or
        $uri.Scheme -ne "https" -or [string]::IsNullOrWhiteSpace($uri.Host)) {
        Write-Host "Loi: webapp_url.txt phai chua mot URL HTTPS hop le; dung lai truoc khi khoi dong." -ForegroundColor Red
        return $false
    }

    $env:WEBAPP_URL = $url
    return $true
}

# WEBAPP_URL: doc tu webapp_url.txt; khong co fallback de tranh dung tunnel da het han.
$urlFile = Join-Path $PSScriptRoot "webapp_url.txt"
if (-not (Set-TrueNestWebAppUrl -UrlFile $urlFile)) {
    exit 1
}

# UNLIMITED_TELEGRAM_IDS: optional local comma-separated test account IDs.
$unlimitedIdsFile = Join-Path $PSScriptRoot "unlimited_ids.txt"
if (Test-Path $unlimitedIdsFile) {
    $unlimitedIds = (Get-Content $unlimitedIdsFile -Raw).Trim()
    if ($unlimitedIds -notmatch '^[0-9]+(,[0-9]+)*$') {
        Write-Host "unlimited_ids.txt chi duoc chua Telegram ID bang chu so, phan cach boi dau phay." -ForegroundColor Red
        exit 1
    }
    $env:UNLIMITED_TELEGRAM_IDS = $unlimitedIds
}

# ADMIN_TELEGRAM_ID: optional local owner id for the self-service test tier.
$adminIdFile = Join-Path $PSScriptRoot "admin_id.txt"
if (Test-Path $adminIdFile) {
    $adminId = (Get-Content $adminIdFile -Raw).Trim()
    if ($adminId -notmatch '^[0-9]+$') {
        Write-Host "admin_id.txt chi duoc chua chu so Telegram ID." -ForegroundColor Red
        exit 1
    }
    $env:ADMIN_TELEGRAM_ID = $adminId
}

# R2_ACCOUNT_ID: optional Cloudflare account ID for TrueNest image uploads.
$r2AccountFile = Join-Path $PSScriptRoot "r2_account.txt"
if (Test-Path $r2AccountFile) {
    $r2AccountId = (Get-Content $r2AccountFile -Raw).Trim()
    if ($r2AccountId -notmatch '^[0-9a-fA-F]+$') {
        Write-Host "r2_account.txt chi duoc chua Cloudflare Account ID dang hex." -ForegroundColor Red
        exit 1
    }
    $env:R2_ACCOUNT_ID = $r2AccountId
}

# Duong dan tuyet doi: dong lenh cua tien trinh chua duong dan nay, nen chi tat dung
# bot/webapp cua thu muc nay, khong dung bot.py cua du an khac.
$botScript = Join-Path $PSScriptRoot "bot.py"
$renterScript = Join-Path $PSScriptRoot "renter_bot.py"
$oldWebScript = Join-Path $PSScriptRoot "webapp\server.py"

# Webapp chay tu ban sao sach cua main (git worktree) canh repo. Webapp doc tep tinh tu dia
# moi request, nen chay ngay trong repo thi phien nao dang sua v2 la mini app that hong theo.
$prodDir = Join-Path (Split-Path $PSScriptRoot -Parent) "TrueNestProd"
$webScript = Join-Path $prodDir "webapp\server.py"
$env:BOT_DB_PATH = Join-Path $PSScriptRoot "broker_bot.db"
$env:R2_PHOTOS_ENABLED = "1"
$env:REPLY_AI = "1"
# pythonw khong co console: bot va webapp ghi log vao logsot.log, logs\webapp.log (xoay vong 5 MB x 5)
$env:TRUENEST_LOG_DIR = Join-Path $PSScriptRoot "logs"

# Bot nap code luc khoi dong: restart khi repo con tep .py sua do = chay code do dang.
$dirty = @(git -C $PSScriptRoot status --porcelain --untracked-files=no -- "*.py" | Where-Object { $_ })
if ($dirty.Count -gt 0 -and -not $env:TRUENEST_FORCE) {
    Write-Host "Repo co $($dirty.Count) tep .py chua commit - khong restart (dat TRUENEST_FORCE=1 neu chac):" -ForegroundColor Red
    $dirty | ForEach-Object { Write-Host "  $_" }
    exit 1
}

if (-not (Test-Path $prodDir)) {
    git -C $PSScriptRoot worktree add --detach $prodDir main
}
git -C $prodDir checkout -q --detach main
if ($LASTEXITCODE -ne 0) {
    Write-Host "Khong cap nhat duoc $prodDir ve main. Dung lai." -ForegroundColor Red
    exit 1
}

function Get-TrueNestProcs {
    Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" |
        Where-Object { $_.CommandLine -and ($_.CommandLine.Contains($botScript) -or
                       $_.CommandLine.Contains($renterScript) -or
                       $_.CommandLine.Contains($webScript) -or $_.CommandLine.Contains($oldWebScript)) }
}

$old = @(Get-TrueNestProcs)
if ($old.Count -gt 0) {
    Write-Host "Tat $($old.Count) ban dang chay..." -ForegroundColor Yellow
    # Bot tu dung em (graceful_stop.py): xu ly xong tin/nut dang do va luu trang thai cho.
    # Chi giet khi qua 30 s ma bot chua thoat (btn11 07/11: giet ngay lam mat cu bam).
    $oldBots = @($old | Where-Object { $_.CommandLine.Contains($botScript) })
    if ($oldBots.Count -gt 0) {
        Set-Content -Path (Join-Path $PSScriptRoot ".bot_stop") -Value "stop" -Encoding ascii
        $deadline = (Get-Date).AddSeconds(30)
        while ((Get-Date) -lt $deadline -and
               @(Get-TrueNestProcs | Where-Object { $_.CommandLine.Contains($botScript) }).Count -gt 0) {
            Start-Sleep -Milliseconds 500
        }
        $stillBots = @(Get-TrueNestProcs | Where-Object { $_.CommandLine.Contains($botScript) }).Count
        if ($stillBots -gt 0) { Write-Host "Bot chua tu dung sau 30 s, tat cung." -ForegroundColor Yellow }
        else { Write-Host "Bot da tu dung em." -ForegroundColor Green }
        Remove-Item -Path (Join-Path $PSScriptRoot ".bot_stop") -ErrorAction SilentlyContinue
    }
    foreach ($p in $old) { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Seconds 2
    $left = @(Get-TrueNestProcs)
    if ($left.Count -gt 0) {
        Write-Host "Khong tat duoc $($left.Count) ban cu (PID $($left.ProcessId -join ', ')). Dung lai, khong bat them." -ForegroundColor Red
        exit 1
    }
}

# Migration chay MOT lan, sau khi tat ban cu va truoc khi bat ban moi: khong tien trinh nao
# dang ghi DB, va webapp khong doc cot ma bot chua kip them. Sao luu vao backups\ truoc.
Write-Host "Migrate DB..." -ForegroundColor Green
Push-Location $PSScriptRoot
python -m db.migrate
$migrateExit = $LASTEXITCODE
Pop-Location
if ($migrateExit -ne 0) {
    Write-Host "Migrate DB loi (exit $migrateExit). Dung lai, khong bat bot/webapp." -ForegroundColor Red
    exit 1
}

Write-Host "Starting webapp..." -ForegroundColor Green
Start-Process pythonw -WorkingDirectory $prodDir -WindowStyle Hidden -ArgumentList "`"$webScript`""

Start-Sleep -Seconds 2

Write-Host "Starting bot..." -ForegroundColor Green
Start-Process pythonw -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -ArgumentList "`"$botScript`""

if ($renterToken) {
    Write-Host "Starting renter bot..." -ForegroundColor Green
    Start-Process pythonw -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -ArgumentList "`"$renterScript`""
}

Start-Sleep -Seconds 5
$now = @(Get-TrueNestProcs)
$mainBots = @($now | Where-Object { $_.CommandLine.Contains($botScript) }).Count
$renterBots = @($now | Where-Object { $_.CommandLine.Contains($renterScript) }).Count
$bots = $mainBots + $renterBots
$webs = @($now | Where-Object { $_.CommandLine.Contains($webScript) }).Count
$expectedBots = if ($renterToken) { 2 } else { 1 }
if (($renterToken -and $bots -eq 2 -and $webs -eq 1) -or
    (-not $renterToken -and $bots -eq 1 -and $webs -eq 1)) {
    if ($renterToken) {
        Write-Host "Done! 2 bot + 1 webapp dang chay ngam." -ForegroundColor Green
    } else {
        Write-Host "Done! 1 bot + 1 webapp dang chay ngam." -ForegroundColor Green
    }
} else {
    Write-Host "Canh bao: dang co $bots bot va $webs webapp (mong doi $expectedBots + 1)." -ForegroundColor Red
    exit 1
}
