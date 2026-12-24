# Runs INSIDE the test PC (tools/deploy_vm/guest.py copies it to C:\qc and starts it on the desktop, as a person would).
# One phase per call; the answer is C:\qc\<name>.json, and C:\qc\<name>.done appears last. ASCII only.
param([string]$Phase, [string]$Name, [string]$Settings = 'C:\qc\settings.json')
$ErrorActionPreference = 'Continue'
$ProgressPreference = 'SilentlyContinue'
$args0 = '-NoProfile -ExecutionPolicy Bypass -File C:\qc\guest.ps1'
if ($Phase -eq 'elevate') { Start-Process powershell.exe -Verb RunAs -ArgumentList "$args0 -Phase register -Name 00_ready"; exit }
if ($Phase -eq 'register') {
    # no Windows Update in the test PC: it took the line from the install, and a restart then needed half an hour (2026-12-03)
    $au = 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU'
    New-Item -Path $au -Force | Out-Null
    New-ItemProperty -Path $au -Name NoAutoUpdate -Value 1 -PropertyType DWord -Force | Out-Null
    # non-blocking sc.exe: Stop-Service -Force hung >15 min on busy wuauserv/UsoSvc in a fresh VM (2026-12-03)
    foreach ($s in 'UsoSvc', 'wuauserv') { & sc.exe config $s start= disabled 2>&1 | Out-Null; & sc.exe stop $s 2>&1 | Out-Null }
    # the task every phase runs from: on the desktop, with administrator rights; what to do is in next.json
    $set = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    Register-ScheduledTask -TaskName miceqc -Action (New-ScheduledTaskAction -Execute powershell.exe -Argument "$args0 -Phase next") -Settings $set `
        -Principal (New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Highest) -Force -ErrorAction Stop | Out-Null
    Unregister-ScheduledTask -TaskName miceqc0 -Confirm:$false -ErrorAction SilentlyContinue
    [IO.File]::WriteAllText('C:\qc\00_ready.done', 'x'); exit
}
if ($Phase -eq 'next') { $n = Get-Content -Raw C:\qc\next.json | ConvertFrom-Json; $Phase = $n.phase; $Name = $n.name }
# keep the headless VM awake during each phase without touching powercfg (Restore-Power caused S3 sleep mid-uninstall, 2026-12-03)
try {
    Add-Type -Name MiceAwake -Namespace Win32 -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
    [Win32.MiceAwake]::SetThreadExecutionState([uint32]2147483651) | Out-Null
} catch { }
$S = Get-Content -Raw -LiteralPath $Settings | ConvertFrom-Json
$Root = $S.root
$Ours = Join-Path $Root 'mice_system'
$utf8 = New-Object Text.UTF8Encoding $false

function Get-State {
    # Everything an installer could leave on a PC, as plain lines that can be compared. Not a list of MICE's things on purpose.
    $o = @()
    foreach ($k in 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall',
                   'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall') {
        foreach ($i in @(Get-ChildItem $k -ErrorAction SilentlyContinue)) { if ($i.GetValue('DisplayName')) { $o += "program $($i.GetValue('DisplayName'))" } }
    }
    $o += @(Get-ScheduledTask -ErrorAction SilentlyContinue | Where-Object { $_.TaskPath -notlike '\Microsoft\*' -and $_.TaskName -notlike 'miceqc*' } | ForEach-Object { "task $($_.TaskName)" })
    $o += @(Get-CimInstance Win32_Service | Where-Object { $_.PathName -notmatch '(?i)\\Windows\\' } | ForEach-Object { "service $($_.Name)" })
    foreach ($d in 'Desktop', 'CommonDesktopDirectory', 'Startup', 'CommonStartup', 'Programs', 'CommonPrograms') {
        $o += @(Get-ChildItem ([Environment]::GetFolderPath($d)) -Recurse -File -Include *.lnk, *.url -ErrorAction SilentlyContinue | ForEach-Object { "shortcut $($_.FullName)" })
    }
    $up = $env:USERPROFILE
    foreach ($d in 'C:\', $env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:ProgramData, $up, "$up\AppData\Local", "$up\AppData\Roaming", "$up\AppData\Local\Programs",
                   "$up\.cache", "$up\.cache\huggingface\hub", "$up\.ssh", "$up\Documents") {
        $o += @(Get-ChildItem -LiteralPath $d -Force -ErrorAction SilentlyContinue | Where-Object { $_.FullName -ne 'C:\qc' } | ForEach-Object { "folder $($_.FullName)" })
    }
    foreach ($w in 'User', 'Machine') {
        $o += @("$([Environment]::GetEnvironmentVariable('Path', $w))" -split ';' | Where-Object { $_ } | ForEach-Object { "path $($_.TrimEnd('\'))" })
        $o += @([Environment]::GetEnvironmentVariables($w).Keys | ForEach-Object { "variable $_" })
    }
    foreach ($p in @('SUB_SLEEP', 'STANDBYIDLE'), @('SUB_SLEEP', 'HIBERNATEIDLE'), @('SUB_VIDEO', 'VIDEOIDLE')) {
        $hex = [regex]::Matches((powercfg /query SCHEME_CURRENT $p[0] $p[1] | Out-String), '0x([0-9a-fA-F]{8})\b')
        if ($hex.Count -ge 2) { $o += "power $($p[1]) $([Convert]::ToInt64($hex[$hex.Count - 2].Groups[1].Value, 16))" }
    }
    $fw = Get-Item 'HKLM:\SYSTEM\CurrentControlSet\Services\SharedAccess\Parameters\FirewallPolicy\FirewallRules'
    $o += @($fw.GetValueNames() | ForEach-Object { if ("$($fw.GetValue($_))" -match '\|App=([^|]+)' -and $Matches[1] -notmatch '(?i)(\\Windows\\|%SystemRoot%|System$)') { "firewall $($Matches[1])" } })
    return @($o | Sort-Object -Unique)
}
function Test-Hub([int]$seconds) {
    $end = (Get-Date).AddSeconds($seconds)
    do {
        try { return (Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 "http://127.0.0.1:$($S.port)/api/version").Content } catch { Start-Sleep -Seconds 3 }
    } while ((Get-Date) -lt $end)
    return ''
}
function Get-ExpectedShortcuts([string]$python, [string]$repo) {
    # Use the installed revision's configuration, not the controller's checkout.
    $reader = @'
import json
import sys
from pathlib import Path

repo = Path(sys.argv[1])
sys.path.insert(0, str(repo / "tools"))
from registry import load

config = repo / "config"
sc = load(config / "install.json")["shortcuts"]
optional = load(config / "install_optional.json", {}).get("shortcuts", [])
names = [sc["hub"]]
if sc.get("network", "").strip():
    names.append(sc["network"].strip())
names += [item["name"].strip() for item in optional
          if isinstance(item, dict) and item.get("name", "").strip() and item.get("launcher", "").strip()]
print(json.dumps([name + ".lnk" for name in names]))
'@
    $out = $reader | & $python - $repo 2>&1 | Out-String
    if ($LASTEXITCODE -ne 0) { throw "cannot read expected MICE shortcuts: $($out.Trim())" }
    foreach ($name in (ConvertFrom-Json -InputObject $out -ErrorAction Stop)) { $name }
}
function Compare-DesktopShortcuts([string[]]$actual, [string[]]$expected) {
    foreach ($name in $expected) {
        if ($actual -notcontains $name) { "missing shortcut: $name" }
    }
    foreach ($name in $actual) {
        if ($expected -notcontains $name) { "unexpected shortcut: $name" }
    }
}
function Get-InstallProblem([string[]]$lines) {
    # The installer's own last line (tools/installer/runner.py) says how the run ended. Nothing = it worked.
    $end = @($lines | Where-Object { $_ -match '=== install ended, code ' }) | Select-Object -Last 1
    if (-not $end) { return 'the install was cut off: its log has no ending line' }
    if ($end -match '=== install ended, code (-?\d+)(?: \| (.*))? ===' -and $Matches[1] -ne '0') { return "the install did not finish (code $($Matches[1])): $($Matches[2])" }
}
function Run-Logged([string]$command, [string]$log) {
    # a window of its own, like the person's: what it prints is kept by its transcript
    $file = "C:\qc\$Name.run.ps1"
    [IO.File]::WriteAllText($file, "Start-Transcript -Path '$log' -Force | Out-Null`r`n$command`r`nStop-Transcript | Out-Null`r`n", $utf8)
    $t = Get-Date
    $p = Start-Process powershell.exe -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $file -PassThru
    $null = $p.Handle; $p.WaitForExit()                       # not -Wait: that also waits for the hub the install starts, so for ever
    return [int]((Get-Date) - $t).TotalSeconds
}

$a = [ordered]@{ phase = $Phase; ok = $true; problems = @() }
function Bad([string]$why) { $script:a.ok = $false; $script:a.problems += $why }
try {
    switch ($Phase) {
        'baseline' { $a.state = @(Get-State); $a.windows = "$((Get-CimInstance Win32_OperatingSystem).Caption) $([Environment]::OSVersion.Version)" }
        'install' {
            foreach ($e in $S.env.PSObject.Properties) { [Environment]::SetEnvironmentVariable($e.Name, $e.Value, 'Process') }
            $a.seconds = Run-Logged "irm $($S.installUrl) | iex" "C:\qc\$Name.log"
            $log = Join-Path $Ours '.local\logs\install.log'
            if (Test-Path $log) {
                Copy-Item $log "C:\qc\$Name.install.log" -Force
                $start = (Select-String -LiteralPath $log -Pattern '=== install started' | Select-Object -Last 1).LineNumber
                $tail = @(Get-Content -LiteralPath $log -Encoding UTF8 | Select-Object -Skip ([int]$start))
                $why = Get-InstallProblem $tail
                if ($why) { Bad $why }
                $a.took = @($tail | Where-Object { $_ -match '\((\w+) took (\d+) s\)' } | ForEach-Object { $null = $_ -match '\((\w+) took (\d+) s\)'; "$($Matches[1]) $($Matches[2])" })
                $a.warnings = @($tail | Where-Object { $_ -match '^\d\d:\d\d:\d\d   ! ' } | ForEach-Object { $_.Substring(9).Trim() })
            } else { Bad 'the installer never started its own log (stopped before tools\install_MICE.py)' }
        }
        'check' {
            # what a person sees after the install: the hub answers, named shortcuts are present, it starts by itself, the voice packages load
            $v = Test-Hub $S.hubWaitSeconds
            $a.hub = $v
            if (-not $v) { Bad "the hub does not answer on port $($S.port)" }
            $sh = New-Object -ComObject WScript.Shell
            $icons = @(Get-ChildItem ([Environment]::GetFolderPath('Desktop')) -Filter *.lnk | Where-Object { $l = $sh.CreateShortcut($_.FullName); "$($l.TargetPath) $($l.Arguments)" -like "*$Root\*" })
            $a.icons = @($icons | ForEach-Object { $_.Name })
            $py = Join-Path $Ours '.local\venv\Scripts\python.exe'
            $a.expectedIcons = @(Get-ExpectedShortcuts $py $Ours)
            foreach ($problem in @(Compare-DesktopShortcuts $a.icons $a.expectedIcons)) { Bad $problem }
            $task = Get-ScheduledTask | Where-Object { "$($_.Actions.Execute) $($_.Actions.Arguments)" -like "*$Root\*" }
            $a.task = "$($task.TaskName)"
            if (-not $task) { Bad 'no auto-start task' }
            $out = & $py -c 'import serial, requests, numpy, faster_whisper, edge_tts, ctranslate2; print(1)' 2>&1 | Out-String
            if ($out.Trim() -ne '1') { Bad "a voice package does not load: $($out.Trim())" }
            $manifest = Join-Path $env:LOCALAPPDATA 'MICE\install_manifest.jsonl'
            $a.listed = if (Test-Path -LiteralPath $manifest) { @([IO.File]::ReadAllLines($manifest)) } else { @() }
            if (-not $a.listed.Count) { Bad 'the installer wrote no list of what it made' }
            $a.folders = @(Get-ChildItem $Root -Force | ForEach-Object { $_.Name })
            $a.usedGB = [math]::Round((Get-ChildItem $Root -Recurse -Force -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum / 1GB, 1)
        }
        'nosignin' {
            # the next start shows the sign-in screen; a task of the system turns sign-in back on later and restarts again
            $k = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon'
            $back = "Set-ItemProperty '$k' AutoAdminLogon 1; Unregister-ScheduledTask miceqc_signin -Confirm:`$false; shutdown.exe /r /t 5 /f"
            $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($back))
            $tr = New-ScheduledTaskTrigger -AtStartup; $tr.Delay = 'PT10M'
            Register-ScheduledTask -TaskName miceqc_signin -Action (New-ScheduledTaskAction -Execute powershell.exe -Argument "-NoProfile -EncodedCommand $enc") `
                -Trigger $tr -Principal (New-ScheduledTaskPrincipal -UserId SYSTEM -RunLevel Highest) -Force -ErrorAction Stop | Out-Null
            Set-ItemProperty $k AutoAdminLogon '0' -ErrorAction Stop
        }
        'uninstall' {
            $env:MICE_YES = '1'; $env:MICE_TOOLS = '1'; $env:MICE_NO_BACKUP = '1'; $env:MICE_ROOT = $Root; $env:MICE_REPORT = "C:\qc\$Name.report.json"
            $a.seconds = Run-Logged "irm $($S.uninstallUrl) | iex" "C:\qc\$Name.log"
            $r = Get-Content -Raw -LiteralPath $env:MICE_REPORT -ErrorAction SilentlyContinue | ConvertFrom-Json
            $a.result = "$($r.result)"; $a.removed = @($r.removed); $a.left = @($r.left)
            if ($a.result -ne 'clean') { Bad "uninstall ended with '$($a.result)'" }
        }
        'state' { $a.state = @(Get-State) }
    }
} catch { Bad "$($_.Exception.Message)" }
[IO.File]::WriteAllText("C:\qc\$Name.json", (ConvertTo-Json $a -Depth 5), $utf8)
[IO.File]::WriteAllText("C:\qc\$Name.done", 'x', $utf8)
