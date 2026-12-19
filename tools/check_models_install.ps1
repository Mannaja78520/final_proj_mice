<#
Installs (or refreshes) the Scheduled Task "MICE Model List Check": runs tools\check_models.py --quiet once a day
(default 09:00, -Time HH:mm to change), as the current user, no admin, no window (pythonw.exe + CREATE_NO_WINDOW).
The report is written to .local\model_check.md; the task never edits config.
  -TaskName   use another name (QC uses a throwaway one)
  -Time       daily start time, default 09:00
Safe to run twice: the old task is replaced. Remove it with tools\check_models_uninstall.ps1.
Run it from the main checkout (E:\final_proj\MICE\mice_system), not from a worktree that will be deleted.
#>
param([string]$TaskName = "MICE Model List Check", [string]$Time = "09:00")
$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot
$script = Join-Path $PSScriptRoot "check_models.py"
$pyw = Get-Command pythonw.exe -ErrorAction SilentlyContinue
if (-not $pyw) { throw "pythonw.exe not found on PATH: install Python or add it to PATH, then run this again" }
# pythonw has no console; the python child is started with CREATE_NO_WINDOW, so agy does not flash a window either
$arg = "`"$script`" --quiet"
$action = New-ScheduledTaskAction -Execute $pyw.Source -Argument $arg -WorkingDirectory $Repo
$trigger = New-ScheduledTaskTrigger -Daily -At $Time
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -Hidden `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 5)
$settings.Priority = 7
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
}
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal `
    -Description "Daily: compare model ids in config with agy models, report to .local\model_check.md (MICE)" | Out-Null
Write-Output "installed '$TaskName': daily $Time, hidden, runs $script"
