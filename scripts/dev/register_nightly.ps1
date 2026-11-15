<#
Dang ky Task Scheduler: chay ca bo test moi ngay 11:00 gio may (Mountain Time = 01:00 gio Viet Nam).
  .\scripts\dev\register_nightly.ps1            # dang ky
  .\scripts\dev\register_nightly.ps1 -Remove    # go bo
Task chay ban sao script o D:\TrueNest\nightly-results (khong phu thuoc worktree dem, vi worktree bi checkout lai moi dem).
Sau khi sua nightly_full.ps1 thi chay lai register de cap nhat ban sao.
#>
param(
    [string]$At = '11:00',
    [string]$TaskName = 'TrueNest-nightly-full-tests',
    [string]$Script = (Join-Path $PSScriptRoot 'nightly_full.ps1'),
    [switch]$Remove
)
if ($Remove) { Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false; Write-Output "Da go $TaskName"; return }
$dst = 'D:\TrueNest\nightly-results\nightly_full.ps1'
New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
Copy-Item $Script $dst -Force
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$dst`""
$trigger = New-ScheduledTaskTrigger -Daily -At $At
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 10) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Get-ScheduledTask -TaskName $TaskName | Select-Object TaskName, State | Format-Table | Out-String | Write-Output
Write-Output "Da dang ky: moi ngay $At. Chay thu ngay: Start-ScheduledTask -TaskName $TaskName"
