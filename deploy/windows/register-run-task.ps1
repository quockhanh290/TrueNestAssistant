<#
Dang ky Scheduled Task "TrueNest-run" cho nguoi dung hien tai: chay start-all.ps1 BEN NGOAI Claude.

Vi sao: bot/webapp mo tu mot phien Claude Code nam trong job object cua Claude desktop; Claude tu cap nhat
(05/12 01:20, AppX su kien 603 ForceApplicationShutdown) la giet ca ba pythonw. Chay qua Task Scheduler thi
tien trinh la con cua dich vu Schedule, khong thuoc job cua Claude.

- Chi chay khi nguoi dung da dang nhap (Interactive token): khong can, khong luu mat khau.
- Khong co trigger: chi chay khi goi (`schtasks /run /tn TrueNest-run`, xem run-bots.ps1).
- Chay lai script nay = cap nhat task cu (Register-ScheduledTask -Force), khong tao task trung.

Dung: powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows\register-run-task.ps1
#>
param(
    [string]$TaskName = 'TrueNest-run',
    [string]$RepoDir = 'D:\TrueNest\TrueNestAssistant'
)
$ErrorActionPreference = 'Stop'

$startAll = Join-Path $RepoDir 'start-all.ps1'
if (-not (Test-Path -LiteralPath $startAll -PathType Leaf)) {
    Write-Host "Khong thay $startAll" -ForegroundColor Red
    exit 1
}

$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$startAll`"" `
    -WorkingDirectory $RepoDir
# Interactive = "chi chay khi nguoi dung da dang nhap", khong luu mat khau.
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
# ExecutionTimeLimit 0 = khong gioi han (mac dinh 72 gio se dung task); khong dung khi chay pin;
# goi trung luc dang chay thi bo qua lan moi.
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -StartWhenAvailable

$task = New-ScheduledTask -Action $action -Principal $principal -Settings $settings `
    -Description 'TrueNest: chay start-all.ps1 ngoai Claude (bot, renter bot, webapp). Khong co trigger; goi bang run-bots.ps1.'
Register-ScheduledTask -TaskName $TaskName -InputObject $task -Force | Out-Null

$t = Get-ScheduledTask -TaskName $TaskName
Write-Host ("Da dang ky {0}: user={1}, logon={2}, trigger={3}, lenh={4} {5}" -f `
    $t.TaskName, $t.Principal.UserId, $t.Principal.LogonType, @($t.Triggers | Where-Object { $_ }).Count,
    $t.Actions[0].Execute, $t.Actions[0].Arguments) -ForegroundColor Green
