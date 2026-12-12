<#
Chay ca bo test ban dem tren Windows, trong worktree rieng (khong dung toi D:\TrueNest\TrueNestAssistant).
  .\scripts\dev\nightly_full.ps1                       # ca bo, 3 luong, origin/main
  .\scripts\dev\nightly_full.ps1 -TestPath tests\test_x.py -Workers 1   # thu duong ong voi tep nho
Ket qua: D:\TrueNest\nightly-results\<yyyy-MM-dd>.txt (tom tat) + .log (log day du) + .<pha>.junit.xml. Giu 14 ban gan nhat.
Ma thoat: 0 sach; 1 co test do; 3 qua han; 4 CHAY HONG (INTERNALERROR / worker chet / so lieu lech) - khong tin ket qua.
#>
param(
    [string]$Repo = 'D:\TrueNest\TrueNestAssistant',      # chi dung de fetch + git worktree add; khong doi working tree cua no
    [string]$Worktree = 'D:\TrueNest\nightly-tests',
    [string]$ResultsDir = 'D:\TrueNest\nightly-results',
    [string[]]$TestPath = @('tests'),
    [int]$Workers = 3,
    [int]$TimeoutMinutes = 480,
    [int]$Keep = 14,
    [string]$Ref = 'origin/main'
)
$ErrorActionPreference = 'Continue'
$started = Get-Date
New-Item -ItemType Directory -Force $ResultsDir | Out-Null
$stamp = $started.ToString('yyyy-MM-dd')
$summary = Join-Path $ResultsDir "$stamp.txt"
$log = Join-Path $ResultsDir "$stamp.log"
function Say($m) { ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) | Add-Content -Encoding utf8 $log }
"" | Set-Content -Encoding utf8 $log
# NIGHTLYFIX 12/12 (2): 11/12 task chet (ma 267014 = bi dung) khi dang cho hang, log chi con dong trong 5 byte, khong .txt:
# khong ai biet no chet luc nao / dang lam gi. Nay: ghi ngay dong bat dau + tom tat tam, nhip tim moi 10 phut khi cho.
Say "bat dau ban dem $stamp, pid $PID, cho hang tang 2"
"CHUA XONG ban dem ${stamp}: bat dau cho hang luc $((Get-Date).ToString('HH:mm')) (pid $PID). Neu tep nay con nguyen sau gio du kien thi tien trinh da bi dung giua chung; xem dong cuoi cua $log de biet luc nao." | Set-Content -Encoding utf8 $summary

# 0. Khanh 11/12: chay luc 13:00 Calgary (03:00 VN) va cho hang tang 2 (D:\TrueNest\.tier2-queue) trong het
#    + khong con pytest -n nao, roi moi chay (toi da 6 gio cho).
$queueDir = 'D:\TrueNest\.tier2-queue'
$waitStart = Get-Date
$lastBeat = Get-Date
while ($true) {
    $live = @(Get-ChildItem $queueDir -Filter *.json -ErrorAction SilentlyContinue | Where-Object {
        try { $j = Get-Content $_.FullName -Raw | ConvertFrom-Json; [bool](Get-Process -Id $j.pid -ErrorAction SilentlyContinue) } catch { $false } })
    $par = @(Get-CimInstance Win32_Process -OperationTimeoutSec 30 -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'pytest' -and $_.CommandLine -match ' -n ?\d' })
    if ($live.Count -eq 0 -and $par.Count -eq 0) { break }
    if (((Get-Date) - $waitStart).TotalHours -ge 6) { Say "cho hang 6 gio, chay luon"; break }
    if (((Get-Date) - $lastBeat).TotalMinutes -ge 10) { Say ("van cho: {0} ve con song, {1} pytest -n" -f $live.Count, $par.Count); $lastBeat = Get-Date }
    Start-Sleep -Seconds 60
}
Say ("cho hang xong sau {0:N0} phut" -f ((Get-Date) - $waitStart).TotalMinutes)
$started = Get-Date

# 1. worktree rieng, detach tai $Ref
git -C $Repo fetch origin 2>&1 | ForEach-Object { Say "fetch: $_" }
if (-not (Test-Path (Join-Path $Worktree '.git'))) {
    Say "tao worktree $Worktree"
    git -C $Repo worktree add --detach $Worktree $Ref 2>&1 | ForEach-Object { Say "worktree: $_" }
} else {
    git -C $Worktree checkout --detach --force $Ref 2>&1 | ForEach-Object { Say "checkout: $_" }
    git -C $Worktree clean -fdq 2>&1 | Out-Null
}
$head = (git -C $Worktree rev-parse --short HEAD).Trim()
if ($LASTEXITCODE -ne 0 -or -not $head) { "LOI: khong dung duoc worktree $Worktree (xem $log)" | Set-Content -Encoding utf8 $summary; exit 2 }
Say "HEAD = $head"

# 2. chay pytest (tien trinh con, co timeout; chi diet cay tien trinh cua chinh no)
# KHONG dung --dist loadgroup/loadfile: ca hai la LoadScope cua xdist; khi mot worker chet va bi thay thi bo lap lich
# sap (KeyError WorkerController gwN) va ca lan chay dung. --dist load thay worker duoc (+ --max-worker-restart).
# uirow (8 Chromium trong mot worker) chay rieng mot pha, khong qua xdist.
$phases = @()
if (($TestPath -join ',') -eq 'tests') {
    $phases += ,@('uirow', @('tests/acceptance/uirow'), 0)
    $phases += ,@('main', @('tests', '--ignore=tests/acceptance/uirow'), $Workers)
} else {
    $phases += ,@('main', @($TestPath), $Workers)
}
$timedOut = $false; $exit = 0
$outs = @(); $xmls = @()
$deadline = $started.AddMinutes($TimeoutMinutes)
# Test dong dau 'night' (tests/night_tests.txt) chi chay khi bat bien nay; ban dem phai chay chung.
$env:TRUENEST_NIGHT = '1'
foreach ($ph in $phases) {
    $name = $ph[0]; $paths = $ph[1]; $n = $ph[2]
    $out = Join-Path $ResultsDir "$stamp.$name.out"
    $err = Join-Path $ResultsDir "$stamp.$name.err"
    $xml = Join-Path $ResultsDir "$stamp.$name.junit.xml"
    Remove-Item $xml -ErrorAction SilentlyContinue
    # --timeout=120 (NIGHTLYFIX 12/12): test cham co y co han rieng trong SLOW_LIMITS_S cua tests/conftest.py.
    $argList = @('-m','pytest') + $paths + @('-p','no:cacheprovider','-q','-rfE','--durations=30','--timeout=120',"--junitxml=$xml")
    if ($n -gt 1) { $argList += @('-n',"$n",'--dist','load','--max-worker-restart=20') }
    Say ("pha ${name}: python " + ($argList -join ' '))
    $p = Start-Process -FilePath python -ArgumentList $argList -WorkingDirectory $Worktree -NoNewWindow -PassThru `
            -RedirectStandardOutput $out -RedirectStandardError $err
    $null = $p.Handle  # giu handle de doc duoc ExitCode
    $left = [int][Math]::Max(1000, ($deadline - (Get-Date)).TotalMilliseconds)
    if (-not $p.WaitForExit($left)) {
        $timedOut = $true
        Say "QUA HAN $TimeoutMinutes phut, dung cay tien trinh pid $($p.Id)"
        taskkill /PID $p.Id /T /F 2>&1 | Out-Null
        $exit = -1
    } else {
        $p.WaitForExit()
        if ($exit -eq 0 -and $p.ExitCode -ne 0) { $exit = $p.ExitCode }
    }
    $outs += $out; $xmls += $xml
    Say "pha $name xong, ma thoat $($p.ExitCode)"
    foreach ($f in @($out, $err)) {
        Add-Content -Encoding utf8 $log ("===== $name : " + (Split-Path $f -Leaf) + " =====")
        Get-Content $f -ErrorAction SilentlyContinue | Add-Content -Encoding utf8 $log
    }
    if ($timedOut) { break }
}
$elapsed = (Get-Date) - $started

# 3. tom tat: ten test do + bang cham nhat lay tu junitxml; INTERNALERROR / worker chet / so lieu lech -> CHAY HONG
# Ban chay that nam o D:\TrueNest\nightly-results (khong co nightly_summary.py): lay ban trong worktree vua checkout.
$sumPy = Join-Path $PSScriptRoot 'nightly_summary.py'
if (-not (Test-Path $sumPy)) { $sumPy = Join-Path $Worktree 'scripts\dev\nightly_summary.py' }
$sumArgs = @($sumPy)
foreach ($o in $outs) { $sumArgs += @('--out', $o) }
foreach ($x in $xmls) { $sumArgs += @('--junit', $x) }
$sumText = @(& python @sumArgs 2>&1 | ForEach-Object { "$_" })
$sumExit = $LASTEXITCODE
if ($sumExit -ne 0 -and -not ($sumText -match 'CHAY HONG')) { $sumText = @("** CHAY HONG ** bo tom tat loi (ma $sumExit)") + $sumText; $sumExit = 4 }
$res = @()
$res += "TrueNest test ban dem $stamp  (commit $head, $Workers luong, $($TestPath -join ' '))"
$res += ("Tong thoi gian: {0:N1} phut ({1:N2} gio); ma thoat pytest: {2}{3}" -f $elapsed.TotalMinutes, $elapsed.TotalHours, $exit, $(if ($timedOut) { '  ** QUA HAN **' } else { '' }))
if ($timedOut) { $res += "** CHAY HONG ** qua han, ket qua khong day du" }
$res += $sumText
$res += ""
$res += "Log day du: $log"
$res += "junitxml: " + ($xmls -join ', ')
$res | Set-Content -Encoding utf8 $summary
Remove-Item $outs -ErrorAction SilentlyContinue
Get-ChildItem $ResultsDir -Filter "$stamp.*.err" -ErrorAction SilentlyContinue | Remove-Item -ErrorAction SilentlyContinue
if ($sumExit -ne 0 -and -not $timedOut) { $exit = 4 }

# 4. giu 14 ban gan nhat (moi ban = .txt + .log + junit.xml)
foreach ($pat in '????-??-??.txt','????-??-??.log','????-??-??.*.junit.xml') {
    Get-ChildItem $ResultsDir -Filter $pat | Sort-Object Name -Descending | Select-Object -Skip ($Keep * $(if ($pat -like '*junit*') { 2 } else { 1 })) | Remove-Item -Force
}
Write-Output ($res -join "`n")
if ($timedOut) { exit 3 } elseif ($exit -eq 4) { exit 4 } elseif ($exit -ne 0) { exit 1 } else { exit 0 }
