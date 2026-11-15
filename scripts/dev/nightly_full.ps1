<#
Chay ca bo test ban dem tren Windows, trong worktree rieng (khong dung toi D:\TrueNest\TrueNestAssistant).
  .\scripts\dev\nightly_full.ps1                       # ca bo, 3 luong, origin/main
  .\scripts\dev\nightly_full.ps1 -TestPath tests\test_x.py -Workers 1   # thu duong ong voi tep nho
Ket qua: D:\TrueNest\nightly-results\<yyyy-MM-dd>.txt (tom tat) + <yyyy-MM-dd>.log (log day du). Giu 14 ban gan nhat.
#>
param(
    [string]$Repo = 'D:\TrueNest\TrueNestAssistant',      # chi dung de fetch + git worktree add; khong doi working tree cua no
    [string]$Worktree = 'D:\TrueNest\nightly-tests',
    [string]$ResultsDir = 'D:\TrueNest\nightly-results',
    [string]$TestPath = 'tests',
    [int]$Workers = 3,
    [int]$TimeoutMinutes = 480,
    [int]$Keep = 14
)
$ErrorActionPreference = 'Continue'
$started = Get-Date
New-Item -ItemType Directory -Force $ResultsDir | Out-Null
$stamp = $started.ToString('yyyy-MM-dd')
$summary = Join-Path $ResultsDir "$stamp.txt"
$log = Join-Path $ResultsDir "$stamp.log"
function Say($m) { ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) | Add-Content -Encoding utf8 $log }
"" | Set-Content -Encoding utf8 $log

# 1. worktree rieng, detach tai origin/main
git -C $Repo fetch origin 2>&1 | ForEach-Object { Say "fetch: $_" }
if (-not (Test-Path (Join-Path $Worktree '.git'))) {
    Say "tao worktree $Worktree"
    git -C $Repo worktree add --detach $Worktree origin/main 2>&1 | ForEach-Object { Say "worktree: $_" }
} else {
    git -C $Worktree checkout --detach --force origin/main 2>&1 | ForEach-Object { Say "checkout: $_" }
    git -C $Worktree clean -fdq 2>&1 | Out-Null
}
$head = (git -C $Worktree rev-parse --short HEAD).Trim()
if ($LASTEXITCODE -ne 0 -or -not $head) { "LOI: khong dung duoc worktree $Worktree (xem $log)" | Set-Content -Encoding utf8 $summary; exit 2 }
Say "HEAD = $head"

# 2. chay pytest (tien trinh con, co timeout; chi diet cay tien trinh cua chinh no)
$out = Join-Path $ResultsDir "$stamp.pytest.out"
$err = Join-Path $ResultsDir "$stamp.pytest.err"
$argList = @('-m','pytest',$TestPath,'-p','no:cacheprovider','--durations=30','-q')
if ($Workers -gt 1) { $argList += @('-n',"$Workers",'--dist','loadgroup') }   # loadgroup: module uirow giu 8 sweep trong mot worker
Say ("chay: python " + ($argList -join ' '))
$p = Start-Process -FilePath python -ArgumentList $argList -WorkingDirectory $Worktree -NoNewWindow -PassThru `
        -RedirectStandardOutput $out -RedirectStandardError $err
$null = $p.Handle  # giu handle de doc duoc ExitCode
$timedOut = $false
if (-not $p.WaitForExit($TimeoutMinutes * 60 * 1000)) {
    $timedOut = $true
    Say "QUA HAN $TimeoutMinutes phut, dung cay tien trinh pid $($p.Id)"
    taskkill /PID $p.Id /T /F 2>&1 | Out-Null
}
if (-not $timedOut) { $p.WaitForExit() }
$exit = if ($timedOut) { -1 } else { $p.ExitCode }
$elapsed = (Get-Date) - $started
Get-Content $out -ErrorAction SilentlyContinue | Add-Content -Encoding utf8 $log
Get-Content $err -ErrorAction SilentlyContinue | Add-Content -Encoding utf8 $log
$lines = @(Get-Content $out -ErrorAction SilentlyContinue)

# 3. tom tat
$sumLine = ($lines | Where-Object { $_ -match '(passed|failed|error|no tests ran).* in [\d\.]+s' } | Select-Object -Last 1)
$failed = @($lines | Where-Object { $_ -match '^(FAILED|ERROR) ' } | Sort-Object -Unique)
$dIdx = ($lines | Select-String -Pattern 'slowest \d+ durations' | Select-Object -First 1)
$slow = @()
if ($dIdx) {
    $slow = @($lines[$dIdx.LineNumber..($lines.Count-1)] | Where-Object { $_ -match '^\s*[\d\.]+s (call|setup|teardown)' } | Select-Object -First 30)
}
$res = @()
$res += "TrueNest test ban dem $stamp  (commit $head, $Workers luong, $TestPath)"
$res += ("Tong thoi gian: {0:N1} phut ({1:N2} gio); ma thoat pytest: {2}{3}" -f $elapsed.TotalMinutes, $elapsed.TotalHours, $exit, $(if ($timedOut) { '  ** QUA HAN **' } else { '' }))
$res += "Ket qua pytest: " + $(if ($sumLine) { $sumLine.Trim('= ') } else { '(khong doc duoc dong tong ket - xem log)' })
$res += ""
$res += "Test do / loi ($($failed.Count)):"
if ($failed.Count) { $res += ($failed | ForEach-Object { "  $_" }) } else { $res += "  (khong co)" }
$res += ""
$res += "30 test cham nhat:"
if ($slow.Count) { $res += ($slow | ForEach-Object { "  $($_.Trim())" }) } else { $res += "  (khong co bang durations)" }
$res += ""
$res += "Log day du: $log"
$res | Set-Content -Encoding utf8 $summary
Remove-Item $out, $err -ErrorAction SilentlyContinue

# 4. giu 14 ban gan nhat (moi ban = .txt + .log)
foreach ($ext in 'txt','log') {
    Get-ChildItem $ResultsDir -Filter "????-??-??.$ext" | Sort-Object Name -Descending | Select-Object -Skip $Keep | Remove-Item -Force
}
Write-Output ($res -join "`n")
if ($timedOut) { exit 3 } elseif ($exit -ne 0) { exit 1 } else { exit 0 }
