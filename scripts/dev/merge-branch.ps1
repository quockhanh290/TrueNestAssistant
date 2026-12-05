<#
.SYNOPSIS
  Gop mot nhanh vao main theo quy trinh co dinh, in mot trang tom tat.

.DESCRIPTION
  1. Dat cay gop (detached) tai origin/main, cherry-pick cac commit "+" trong `git cherry`.
  2. Tang nhanh (danh sach tep trong .coord/test-timing-2026-11-15/fast_tier_files.txt).
  3. Tang 2 (toan bo tests tru acceptance, -n 3) neu can; co khoa C:\tmp\tier2.lock.
  4. -Push: push HEAD len main (chi fast-forward) neu khong co test do that.
  5. -Deploy: pull o repo chinh, run-bots.ps1, deploy-staging.ps1 <hash>.
  6. In tom tat <= 25 dong + JSON vao C:\tmp\merge-reports\.

  -DryRun: chi in quyet dinh tang 2 va thu khoa (khong git, khong test).
  Tep ASCII thuan (PS 5.1 doc UTF-8 khong BOM nhu ANSI).
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Branch,
    [string]$Tree = 'C:\tmp\merge-zt',
    [ValidateSet('auto', 'yes', 'no')][string]$Tier2 = 'auto',
    [switch]$Push,
    [switch]$Deploy,
    [string]$Repo = 'D:\TrueNest\TrueNestAssistant',
    [string]$LockPath = 'C:\tmp\tier2.lock',
    [int]$LockWaitSec = 3600,
    [string]$ReportDir = 'C:\tmp\merge-reports',
    [switch]$DryRun,
    [string[]]$ChangedFiles = @()
)

$ErrorActionPreference = 'Continue'

# Tep loi: diff cham mot trong cac tep nay (so khop theo duoi duong dan) thi tang 2 chay o che do auto.
$CoreFiles = @(
    'db.py',
    'webapp/server.py',
    'webapp/static/v2/api2.js',
    'webapp/static/v2/ui2.js',
    'webapp/static/v3/api2.js',
    'webapp/static/v3/ui2.js',
    'tests/conftest.py',
    'conftest.py',
    'requirements.txt',
    'pytest.ini'
)

$Tier1Timeout = 120
$Tier2CapMin = 45
$LockStaleHours = 3

# ---------- ham phu ----------
function Test-Tier2Needed {
    param([string]$Mode, [string[]]$Files)
    if ($Mode -eq 'yes') { return @{ run = $true; reason = 'Tier2=yes'; hits = @() } }
    if ($Mode -eq 'no') { return @{ run = $false; reason = 'Tier2=no'; hits = @() } }
    $hits = @()
    # -File khong tach mang: chap nhan "a,b" trong mot phan tu
    $Files = @($Files | ForEach-Object { $_ -split ',' })
    foreach ($f in $Files) {
        $n = ($f -replace '\\', '/').Trim()
        if (-not $n) { continue }
        foreach ($c in $CoreFiles) {
            if ($n -eq $c -or $n.EndsWith('/' + $c)) { $hits += $n; break }
        }
    }
    if ($hits.Count -gt 0) {
        return @{ run = $true; reason = 'auto: cham tep loi ' + (($hits | Select-Object -Unique) -join ','); hits = $hits }
    }
    return @{ run = $false; reason = 'auto: khong cham tep loi'; hits = @() }
}

function Test-PidAlive {
    param([int]$ProcId)
    if ($ProcId -le 0) { return $false }
    return [bool](Get-Process -Id $ProcId -ErrorAction SilentlyContinue)
}

function Get-LockState {
    # tra 'free' | 'held' | 'stale'
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return 'free' }
    $txt = ''
    try { $txt = (Get-Content -LiteralPath $Path -Raw -ErrorAction Stop) } catch { return 'held' }
    $parts = ($txt.Trim() -split '\|')
    $lockPid = 0
    [void][int]::TryParse($parts[0], [ref]$lockPid)
    $when = [datetime]::MinValue
    $okTime = $false
    if ($parts.Count -ge 2) { $okTime = [datetime]::TryParse($parts[1], [ref]$when) }
    if (-not $okTime) { $when = (Get-Item -LiteralPath $Path).LastWriteTime }
    if (((Get-Date) - $when).TotalHours -gt $LockStaleHours) { return 'stale' }
    if (-not (Test-PidAlive $lockPid)) { return 'stale' }
    return 'held'
}

function Enter-Lock {
    # tra $true neu lay duoc khoa; $false neu het thoi gian cho
    param([string]$Path, [int]$WaitSec)
    $sw = [Diagnostics.Stopwatch]::StartNew()
    while ($true) {
        $st = Get-LockState $Path
        if ($st -eq 'stale') { Remove-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue; $st = 'free' }
        if ($st -eq 'free') {
            try {
                $fs = [IO.File]::Open($Path, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::Read)
                $bytes = [Text.Encoding]::ASCII.GetBytes("$PID|" + (Get-Date).ToString('o'))
                $fs.Write($bytes, 0, $bytes.Length)
                $fs.Close()
                return $true
            } catch { }  # co nguoi khac vua tao: vong lai
        }
        if ($sw.Elapsed.TotalSeconds -ge $WaitSec) { return $false }
        Start-Sleep -Seconds ([Math]::Min(15, [Math]::Max(1, [int]($WaitSec / 4))))
    }
}

function Exit-Lock {
    param([string]$Path)
    # chi xoa khoa cua chinh minh
    if (Test-Path -LiteralPath $Path) {
        $txt = ''
        try { $txt = (Get-Content -LiteralPath $Path -Raw) } catch { }
        if ($txt.Trim().StartsWith("$PID|")) { Remove-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue }
    }
}

function Invoke-Git {
    # chay git, tra ve mang dong; ma thoat o $script:GitExit (lay NGAY sau lenh)
    $out = & git @args 2>&1 | ForEach-Object { "$_" }
    $script:GitExit = $LASTEXITCODE
    return $out
}

function Parse-PytestSummary {
    param([string[]]$Lines)
    $r = @{ passed = 0; failed = 0; error = 0; skipped = 0; failedIds = @() }
    $sumLine = $null
    foreach ($l in $Lines) { if ($l -match '\d+ (passed|failed|errors?|skipped)\b.* in [\d\.]+s') { $sumLine = $l } }
    if ($sumLine) {
        foreach ($m in [regex]::Matches($sumLine, '(\d+) (passed|failed|errors?|skipped)')) {
            $n = [int]$m.Groups[1].Value
            switch -Regex ($m.Groups[2].Value) {
                '^passed' { $r.passed = $n }
                '^failed' { $r.failed = $n }
                '^error' { $r.error = $n }
                '^skipped' { $r.skipped = $n }
            }
        }
    }
    $ids = @()
    foreach ($l in $Lines) {
        if ($l -match '^(FAILED|ERROR) (\S+)') { $ids += $Matches[2] }
    }
    $r.failedIds = @($ids | Select-Object -Unique)
    $r.hasSummary = [bool]$sumLine
    return $r
}

function Invoke-Pytest {
    # chay pytest voi tran thoi gian; tra ve @{exit; lines; timedOut}
    param([string]$WorkDir, [string]$ArgString, [int]$CapSec, [string]$Tag)
    $tmp = Join-Path $env:TEMP ("mb-$Tag-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
    $o = "$tmp.out"; $e = "$tmp.err"
    $p = Start-Process -FilePath 'python' -ArgumentList $ArgString -WorkingDirectory $WorkDir `
        -RedirectStandardOutput $o -RedirectStandardError $e -NoNewWindow -PassThru
    $null = $p.Handle   # PS 5.1: khong giu handle thi ExitCode tra ve rong
    $timedOut = $false
    if (-not $p.WaitForExit([Math]::Max(1, $CapSec) * 1000)) {
        $timedOut = $true
        & taskkill /PID $p.Id /T /F 2>&1 | Out-Null
    }
    $code = if ($timedOut) { -1 } else { $p.ExitCode }
    $lines = @()
    if (Test-Path $o) { $lines = @(Get-Content $o -ErrorAction SilentlyContinue) }
    Remove-Item $o, $e -Force -ErrorAction SilentlyContinue
    return @{ exit = $code; lines = $lines; timedOut = $timedOut }
}

function Invoke-Tier {
    param([string]$Name, [string]$WorkDir, [string]$ArgString, [Diagnostics.Stopwatch]$Clock, [int]$CapSec)
    $res = [ordered]@{ name = $Name; passed = 0; failed = 0; flaky = 0; red = 0; note = ''; flakyIds = @(); redIds = @() }
    $run = Invoke-Pytest -WorkDir $WorkDir -ArgString $ArgString -CapSec $CapSec -Tag $Name
    $sum = Parse-PytestSummary $run.lines
    $res.passed = $sum.passed
    if ($run.timedOut) { $res.note = 'het tran thoi gian'; $res.red = 1; $res.redIds = @('TIMEOUT'); return $res }
    $bad = @($sum.failedIds)
    $res.failed = $bad.Count
    if ($run.exit -ne 0 -and $bad.Count -eq 0) {
        # pytest do nhung khong co test cu the (loi thu thap, khong co test...)
        $res.note = "pytest exit $($run.exit) khong co test do cu the"
        $res.red = 1; $res.redIds = @('PYTEST_EXIT_' + $run.exit)
        return $res
    }
    foreach ($id in $bad) {
        $nid = ($id -split ' - ')[0]
        $left = $CapSec - [int]$Clock.Elapsed.TotalSeconds
        if ($left -le 10) { $res.red++; $res.redIds += $nid; continue }
        $rr = Invoke-Pytest -WorkDir $WorkDir -ArgString "-m pytest `"$nid`" --timeout=$Tier1Timeout -q -p no:cacheprovider" -CapSec ([Math]::Min($left, 600)) -Tag 'rerun'
        if ($rr.exit -eq 0 -and -not $rr.timedOut) { $res.flaky++; $res.flakyIds += $nid } else { $res.red++; $res.redIds += $nid }
    }
    return $res
}

# ---------- dry-run ----------
$tierDecision = $null
if ($DryRun) {
    $d = Test-Tier2Needed -Mode $Tier2 -Files $ChangedFiles
    Write-Output ("DECISION tier2=" + $(if ($d.run) { 'run' } else { 'skip' }) + " reason=" + $d.reason)
    if ($d.run) {
        $got = Enter-Lock -Path $LockPath -WaitSec $LockWaitSec
        if ($got) {
            try { Write-Output 'LOCK acquired' } finally { Exit-Lock $LockPath }
            Write-Output 'LOCK released'
        } else {
            Write-Output 'LOCK timeout'
            exit 3
        }
    }
    exit 0
}

# ---------- chay that ----------
$report = [ordered]@{
    branch = $Branch; tree = $Tree; started = (Get-Date).ToString('o'); picked = @(); conflict = @()
    tier1 = $null; tier2 = $null; tier2Decision = ''; pushed = ''; deploy = @(); verdict = ''
}
$exitCode = 0
$redTotal = 0

function Write-Report {
    New-Item -ItemType Directory -Force -Path $ReportDir | Out-Null
    $safe = ($Branch -replace '[^A-Za-z0-9_.-]', '_')
    $file = Join-Path $ReportDir ((Get-Date).ToString('yyyyMMdd-HHmmss') + "-$safe.json")
    $report.finished = (Get-Date).ToString('o')
    ($report | ConvertTo-Json -Depth 6) | Set-Content -LiteralPath $file -Encoding UTF8
    return $file
}

function Show-Summary {
    $L = New-Object System.Collections.Generic.List[string]
    $L.Add("== merge-branch: $($report.branch) -> $Tree ==")
    $L.Add("Commit da pick ($($report.picked.Count)): " + (($report.picked | Select-Object -First 8 | ForEach-Object { $_ }) -join '; '))
    if ($report.picked.Count -gt 8) { $L.Add("  ... va $($report.picked.Count - 8) commit nua") }
    if ($report.conflict.Count) { $L.Add('XUNG DOT: ' + ($report.conflict -join ', ')) }
    foreach ($t in @($report.tier1, $report.tier2)) {
        if ($t) {
            $L.Add("$($t.name): qua $($t.passed) | do-that $($t.red) | flaky-duoi-tai $($t.flaky)" + $(if ($t.note) { " | $($t.note)" } else { '' }))
            if ($t.redIds.Count) { $L.Add('  do that: ' + (($t.redIds | Select-Object -First 5) -join ', ')) }
            if ($t.flakyIds.Count) { $L.Add('  flaky duoi tai: ' + (($t.flakyIds | Select-Object -First 5) -join ', ')) }
        }
    }
    $L.Add("Tang 2: $($report.tier2Decision)")
    $L.Add('Push: ' + $(if ($report.pushed) { $report.pushed } else { 'khong' }))
    if ($report.deploy.Count) { foreach ($x in $report.deploy) { $L.Add("Deploy: $x") } } else { $L.Add('Deploy: khong') }
    $L.Add("Ket luan: $($report.verdict)")
    $L | Select-Object -First 25 | ForEach-Object { Write-Output $_ }
}

try {
    # --- 1. cay gop + cherry-pick
    [void](Invoke-Git -C $Repo fetch origin --quiet)
    if (-not (Test-Path (Join-Path $Tree '.git'))) {
        $o = Invoke-Git -C $Repo worktree add --detach $Tree origin/main
        if ($script:GitExit -ne 0) { throw "khong tao duoc cay gop: $($o -join ' ')" }
    }
    [void](Invoke-Git -C $Tree cherry-pick --abort)
    [void](Invoke-Git -C $Tree checkout --detach --force origin/main)
    if ($script:GitExit -ne 0) { throw 'checkout origin/main that bai' }
    [void](Invoke-Git -C $Tree reset --hard origin/main)

    $cherry = Invoke-Git -C $Tree cherry origin/main $Branch
    if ($script:GitExit -ne 0) { throw "git cherry that bai (nhanh '$Branch' ton tai?): $($cherry -join ' ')" }
    $plus = @($cherry | Where-Object { $_ -match '^\+ ([0-9a-f]{7,40})' } | ForEach-Object { ($_ -split ' ')[1] })
    foreach ($sha in $plus) {
        $subj = (Invoke-Git -C $Tree log -1 --format=%s $sha) -join ' '
        $o = Invoke-Git -C $Tree cherry-pick $sha
        if ($script:GitExit -ne 0) {
            $report.conflict = @(Invoke-Git -C $Tree diff --name-only --diff-filter=U)
            [void](Invoke-Git -C $Tree cherry-pick --abort)
            $report.verdict = "DUNG: xung dot o $($sha.Substring(0,8))"
            $exitCode = 2
            throw 'CONFLICT'
        }
        $report.picked += ($sha.Substring(0, 8) + ' ' + $subj)
    }
    if ($plus.Count -eq 0) { $report.verdict = 'Khong co commit "+" de gop'; $exitCode = 1; throw 'NOTHING' }

    # --- 2. tang nhanh
    $listFile = Join-Path $Tree '.coord\test-timing-2026-11-15\fast_tier_files.txt'
    $files = @()
    foreach ($ln in (Get-Content $listFile)) {
        $f = ($ln -split '#')[0].Trim()
        if ($f -and (Test-Path (Join-Path $Tree $f))) { $files += $f }
    }
    $clock1 = [Diagnostics.Stopwatch]::StartNew()
    $arg1 = '-m pytest ' + (($files | ForEach-Object { '"' + $_ + '"' }) -join ' ') + " --timeout=$Tier1Timeout -q -p no:cacheprovider -rfE"
    $report.tier1 = Invoke-Tier -Name 'tang1' -WorkDir $Tree -ArgString $arg1 -Clock $clock1 -CapSec 1800
    $redTotal += $report.tier1.red

    # --- 3. tang 2
    $changed = @(Invoke-Git -C $Tree diff --name-only origin/main HEAD)
    $d = Test-Tier2Needed -Mode $Tier2 -Files $changed
    $report.tier2Decision = $(if ($d.run) { 'chay - ' } else { 'bo qua - ' }) + $d.reason
    if ($d.run) {
        $locked = $false
        try {
            $locked = Enter-Lock -Path $LockPath -WaitSec $LockWaitSec
            if (-not $locked) {
                $report.tier2 = [ordered]@{ name = 'tang2'; passed = 0; failed = 0; flaky = 0; red = 1; note = 'khong lay duoc khoa tier2 trong han'; flakyIds = @(); redIds = @('LOCK_TIMEOUT') }
                $redTotal += 1
            } else {
                $clock2 = [Diagnostics.Stopwatch]::StartNew()
                $arg2 = "-m pytest tests --ignore=tests/acceptance -n 3 --timeout=$Tier1Timeout -q -p no:cacheprovider -rfE"
                $report.tier2 = Invoke-Tier -Name 'tang2' -WorkDir $Tree -ArgString $arg2 -Clock $clock2 -CapSec ($Tier2CapMin * 60)
                $redTotal += $report.tier2.red
            }
        } finally {
            if ($locked) { Exit-Lock $LockPath }
        }
    }

    if ($redTotal -gt 0) { $report.verdict = "DO THAT: $redTotal test"; $exitCode = 4 } else { $report.verdict = 'XANH' }

    # --- 4. push
    $head = (Invoke-Git -C $Tree rev-parse HEAD)[0]
    if ($Push) {
        if ($redTotal -gt 0) {
            $report.pushed = 'bo qua (co test do that)'
        } else {
            $o = Invoke-Git -C $Tree push origin HEAD:refs/heads/main
            if ($script:GitExit -eq 0) { $report.pushed = $head; $report.verdict += ' + da push' }
            else { $report.pushed = "that bai: $($o -join ' ')"; $exitCode = 5 }
        }
    }

    # --- 5. deploy
    if ($Deploy) {
        if (-not ($report.pushed -and $report.pushed -eq $head)) {
            $report.deploy += 'bo qua: chua push thanh cong'
        } else {
            [void](Invoke-Git -C $Repo pull --ff-only)
            $e1 = $script:GitExit
            $report.deploy += "pull --ff-only: exit $e1"
            if ($e1 -eq 0) {
                & "$Repo\run-bots.ps1"
                $e2 = $LASTEXITCODE; $ok2 = $?
                $report.deploy += "run-bots: exit $e2 ok=$ok2"
                & "$Repo\deploy\vps\deploy-staging.ps1" $head
                $e3 = $LASTEXITCODE; $ok3 = $?
                $report.deploy += "deploy-staging $($head.Substring(0,8)): exit $e3 ok=$ok3"
                if ($e3 -ne 0 -and $exitCode -eq 0) { $exitCode = 6 }
            } elseif ($exitCode -eq 0) { $exitCode = 6 }
        }
    }
} catch {
    if ("$_" -ne 'CONFLICT' -and "$_" -ne 'NOTHING') {
        $report.verdict = "LOI: $_"
        if ($exitCode -eq 0) { $exitCode = 9 }
    }
} finally {
    $rf = Write-Report
    Show-Summary
    Write-Output "JSON: $rf"
}
exit $exitCode
