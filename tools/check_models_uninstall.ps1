<#
Removes the Scheduled Task made by tools\check_models_install.ps1. Safe to run when it is not installed.
#>
param([string]$TaskName = "MICE Model List Check")
if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    Write-Output "removed '$TaskName'"
} else {
    Write-Output "'$TaskName' was not installed"
}
