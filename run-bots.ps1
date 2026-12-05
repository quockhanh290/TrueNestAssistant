<#
Khoi dong lai bot + renter bot + webapp QUA Scheduled Task "TrueNest-run" (dang ky bang
deploy\windows\register-run-task.ps1), de cac pythonw khong nam trong job object cua Claude desktop.
Phien Claude goi script nay thay vi goi thang start-all.ps1: Claude tu cap nhat se giet moi tien trinh
trong job cua no (05/12 01:20 mat ca 3 bot).

Script: ghi lai PID cu -> schtasks /run -> cho (toi da -TimeoutSec) toi khi co du pythonw MOI va het ban cu
-> in PID, gio khoi dong, chuoi tien trinh cha, va co nam chung job voi phien dang goi khong.
Ma thoat: 0 dat; 1 task khong chay duoc; 2 qua han ma chua du tien trinh moi; 3 co tien trinh chung job.
#>
param(
    [string]$TaskName = 'TrueNest-run',
    [int]$TimeoutSec = 180
)
$ErrorActionPreference = 'Continue'

$botScript = Join-Path $PSScriptRoot 'bot.py'
$renterScript = Join-Path $PSScriptRoot 'renter_bot.py'
$webScript = Join-Path (Join-Path (Split-Path $PSScriptRoot -Parent) 'TrueNestProd') 'webapp\server.py'
$expected = if (Test-Path (Join-Path $PSScriptRoot 'renter_token.txt')) { 3 } else { 2 }

function Get-TrueNestProcs {
    Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" |
        Where-Object { $_.CommandLine -and ($_.CommandLine.Contains($botScript) -or
                       $_.CommandLine.Contains($renterScript) -or $_.CommandLine.Contains($webScript)) }
}

$oldIds = @(Get-TrueNestProcs | ForEach-Object { [int]$_.ProcessId })
Write-Host "Ban cu: $($oldIds.Count) tien trinh (PID $($oldIds -join ', '))"

$t0 = Get-Date
schtasks /run /tn $TaskName | Out-Host
if ($LASTEXITCODE -ne 0) {
    Write-Host "schtasks /run $TaskName loi (ma $LASTEXITCODE). Da dang ky task chua? deploy\windows\register-run-task.ps1" -ForegroundColor Red
    exit 1
}

$deadline = $t0.AddSeconds($TimeoutSec)
$new = @()
while ((Get-Date) -lt $deadline) {
    $all = @(Get-TrueNestProcs)
    $new = @($all | Where-Object { $oldIds -notcontains [int]$_.ProcessId })
    $stale = @($all | Where-Object { $oldIds -contains [int]$_.ProcessId })
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($task.State -ne 'Running' -and ($new.Count -ge $expected -and $stale.Count -eq 0 -or
        ((Get-Date) - $t0).TotalSeconds -gt 20)) { break }   # xong, hoac start-all da thoat ma thieu
    Start-Sleep -Seconds 2
}
$info = Get-ScheduledTaskInfo -TaskName $TaskName -ErrorAction SilentlyContinue
Write-Host ("Task {0}: lan chay cuoi {1}, ket qua {2}" -f $TaskName, $info.LastRunTime, $info.LastTaskResult)

# Tien trinh trong job cua phien dang goi (NULL = job cua chinh tien trinh nay).
$jobIds = @()
try {
    Add-Type -ErrorAction Stop -TypeDefinition @'
using System; using System.Runtime.InteropServices;
public static class TnJob {
  [DllImport("kernel32.dll", SetLastError=true)]
  static extern bool QueryInformationJobObject(IntPtr hJob, int cls, IntPtr info, int len, IntPtr ret);
  [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
  [DllImport("kernel32.dll")] static extern bool IsProcessInJob(IntPtr p, IntPtr j, out bool r);
  public static long[] MyJobPids() {
    bool inJob; IsProcessInJob(GetCurrentProcess(), IntPtr.Zero, out inJob);
    if (!inJob) return new long[0];
    int n = 4096, len = 8 + n * IntPtr.Size; IntPtr buf = Marshal.AllocHGlobal(len);
    try {
      if (!QueryInformationJobObject(IntPtr.Zero, 3, buf, len, IntPtr.Zero)) return null;
      int cnt = Marshal.ReadInt32(buf, 4); long[] r = new long[cnt];
      for (int i = 0; i < cnt; i++) r[i] = Marshal.ReadIntPtr(buf, 8 + i * IntPtr.Size).ToInt64();
      return r;
    } finally { Marshal.FreeHGlobal(buf); }
  }
}
'@
    $jobIds = @([TnJob]::MyJobPids())
} catch { Write-Host "Khong doc duoc job cua phien goi: $_" -ForegroundColor Yellow }

$shared = 0
foreach ($p in ($new | Sort-Object CreationDate)) {
    $chain = @(); $cur = $p
    for ($i = 0; $i -lt 8; $i++) {
        $par = Get-CimInstance Win32_Process -Filter "ProcessId=$($cur.ParentProcessId)" -ErrorAction SilentlyContinue
        if (-not $par -or $par.CreationDate -gt $cur.CreationDate) { $chain += "$($cur.ParentProcessId)(da thoat)"; break }
        $chain += "$($par.Name)#$($par.ProcessId)"; $cur = $par
    }
    $inMyJob = $jobIds -contains [long]$p.ProcessId
    if ($inMyJob) { $shared++ }
    $script = ($p.CommandLine -split '"' | Where-Object { $_ -like '*.py' } | Select-Object -First 1)
    Write-Host ("PID {0}  khoi dong {1:HH:mm:ss}  {2}  cha: {3}  chung-job-phien-goi: {4}" -f `
        $p.ProcessId, $p.CreationDate, (Split-Path $script -Leaf), ($chain -join ' <- '), $inMyJob)
}

if ($new.Count -lt $expected) {
    Write-Host "QUA HAN ${TimeoutSec}s: moi co $($new.Count)/$expected tien trinh moi. Xem logs\ hoac chay .\start-all.ps1 truc tiep." -ForegroundColor Red
    exit 2
}
if ($shared -gt 0) { Write-Host "$shared tien trinh nam chung job voi phien goi." -ForegroundColor Red; exit 3 }
Write-Host "Dat: $($new.Count) tien trinh moi, ngoai job cua phien goi." -ForegroundColor Green
exit 0
