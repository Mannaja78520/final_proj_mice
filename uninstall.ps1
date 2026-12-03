# MICE one-command uninstaller. ASCII only (Thai is \uXXXX escapes so it survives `irm | iex`).
#
#   irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/uninstall.ps1 | iex
#
# Removes everything MICE installed: stops running Hub/Ollama/friend processes, removes the
# Windows auto-start scheduled task, removes Desktop shortcuts, and deletes the install folder
# (default C:\MICE, including MICE_system, Face_Regonize, All-Jao-Games, Ollama, models, venv).
# Does NOT uninstall system Git / Python / Visual C++ Runtime so other apps are not affected.
# Options:
#   $env:MICE_ROOT = 'D:\MICE'   install folder to remove (default C:\MICE)
#   $env:MICE_YES  = '1'         skip the confirmation prompt
& {
    $ErrorActionPreference = 'Continue'
    try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }

    $Root = if ($env:MICE_ROOT) { $env:MICE_ROOT } else { 'C:\MICE' }
    $Ours = Join-Path $Root 'MICE_system'

    Write-Host ''
    Write-Host ([regex]::Unescape('  \u0e01\u0e33\u0e25\u0e31\u0e07\u0e08\u0e30\u0e25\u0e1a MICE \u0e17\u0e31\u0e49\u0e07\u0e2b\u0e21\u0e14\u0e17\u0e35\u0e48\u0e15\u0e34\u0e14\u0e15\u0e31\u0e49\u0e07\u0e44\u0e27\u0e49\u0e43\u0e19: ') + $Root)
    Write-Host ("  This will completely remove MICE from: $Root")
    Write-Host ([regex]::Unescape('  (\u0e2b\u0e22\u0e38\u0e14\u0e42\u0e1b\u0e23\u0e41\u0e01\u0e23\u0e21 + \u0e25\u0e1a auto-start + \u0e25\u0e1a\u0e44\u0e2d\u0e04\u0e2d\u0e19\u0e1a\u0e19\u0e2b\u0e19\u0e49\u0e32\u0e08\u0e2d + \u0e25\u0e1a\u0e42\u0e1f\u0e25\u0e40\u0e14\u0e2d\u0e23\u0e4c ') + $Root + ')')
    Write-Host ''

    if ($env:MICE_YES -ne '1') {
        $ans = Read-Host '  Type YES to confirm (or press Enter to cancel)'
        if ($ans -ne 'YES') {
            Write-Host ([regex]::Unescape('  \u0e22\u0e01\u0e40\u0e25\u0e34\u0e01\u0e41\u0e25\u0e49\u0e27 \u0e44\u0e21\u0e48\u0e21\u0e35\u0e2d\u0e30\u0e44\u0e23\u0e16\u0e39\u0e01\u0e25\u0e1a'))
            Write-Host '  Cancelled. Nothing was removed.'
            return
        }
    }

    # 1. Stop MICE Hub supervisor cleanly if present
    $py  = Join-Path $Ours '.local\venv\Scripts\python.exe'
    $sup = Join-Path $Ours 'main_python\supervisor.py'
    if ((Test-Path $py) -and (Test-Path $sup)) {
        Write-Host '  Stopping MICE Hub...'
        try { & $py $sup --stop 2>$null | Out-Null } catch { }
        Start-Sleep -Seconds 2
    }

    # 2. Stop any remaining processes running from inside $Root (Hub, Voice, Ollama, Reconize, Node)
    $rootNorm = $Root.TrimEnd('\').ToLowerInvariant()
    try {
        Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
            ($_.ExecutablePath -and $_.ExecutablePath.ToLowerInvariant().StartsWith($rootNorm)) -or
            ($_.CommandLine -and $_.CommandLine.ToLowerInvariant().Contains($rootNorm))
        } | ForEach-Object {
            if ($_.ProcessId -ne $PID) {
                try { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue } catch { }
            }
        }
    } catch { }
    Start-Sleep -Seconds 1

    # 3. Remove Windows auto-start Scheduled Task
    Write-Host '  Removing auto-start task...'
    try { Unregister-ScheduledTask -TaskName 'MICE Hub' -Confirm:$false -ErrorAction SilentlyContinue } catch { }

    # 4. Remove Desktop shortcuts
    Write-Host '  Removing desktop shortcuts...'
    $desk = [Environment]::GetFolderPath('Desktop')
    foreach ($name in 'MICE Hub.lnk', 'MICE Hub page.url', 'MICE stop.lnk', 'MICE update.lnk') {
        $p = Join-Path $desk $name
        if (Test-Path $p) { Remove-Item -Force -ErrorAction SilentlyContinue $p }
    }

    # 5. Delete the install folder ($Root)
    if (Test-Path $Root) {
        Write-Host "  Removing folder $Root ..."
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $Root
        if (Test-Path $Root) {
            # Fallback for read-only .git objects or long paths
            cmd /c "rd /s /q `"$Root`"" 2>$null | Out-Null
        }
    }

    if (Test-Path $Root) {
        Write-Host ([regex]::Unescape('  \u0e25\u0e1a\u0e1a\u0e32\u0e07\u0e44\u0e1f\u0e25\u0e4c\u0e44\u0e21\u0e48\u0e44\u0e14\u0e49 (\u0e2d\u0e32\u0e08\u0e21\u0e35\u0e42\u0e1b\u0e23\u0e41\u0e01\u0e23\u0e21\u0e40\u0e1b\u0e34\u0e14\u0e04\u0e49\u0e32\u0e07): \u0e23\u0e35\u0e2a\u0e15\u0e32\u0e23\u0e4c\u0e17\u0e41\u0e25\u0e49\u0e27\u0e23\u0e31\u0e19\u0e04\u0e33\u0e2a\u0e31\u0e48\u0e07\u0e40\u0e14\u0e34\u0e21\u0e2d\u0e35\u0e01\u0e04\u0e23\u0e31\u0e49\u0e07'))
        Write-Host "  Some files in $Root are still locked. Restart Windows and run this command again."
    } else {
        Write-Host ''
        Write-Host ([regex]::Unescape('  \u0e25\u0e1a MICE \u0e17\u0e31\u0e49\u0e07\u0e2b\u0e21\u0e14\u0e40\u0e23\u0e35\u0e22\u0e1a\u0e23\u0e49\u0e2d\u0e22\u0e41\u0e25\u0e49\u0e27'))
        Write-Host '  MICE has been completely removed.'
    }
}
