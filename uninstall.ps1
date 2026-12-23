# MICE one-command uninstaller. ASCII only (Thai is \uXXXX escapes so it survives `irm | iex`).
#
#   irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/uninstall.ps1 | iex
#
# Takes away what the installer put on this PC and nothing else. Two sources, so nothing is listed by hand:
#   1. the list the installer wrote while it worked (%LOCALAPPDATA%\MICE\install_manifest.jsonl, tools\installer\manifest.py)
#   2. a look at Windows: every program running, auto-start task, shortcut, firewall rule and PATH entry that
#      points INTO the install folder, whoever made it
# At the end it looks again and says what is left. Your own work (projects, settings, photos, face database) is
# copied to Documents\MICE-backup-<date> first. Works without Python, and when the install folder is already gone.
# Options are environment variables set BEFORE the command:
#   $env:MICE_ROOT = 'D:\MICE'     install folder to remove (default C:\MICE)
#   $env:MICE_DRY = '1'            only show the list, remove nothing
#   $env:MICE_YES = '1'            do not ask
#   $env:MICE_TOOLS = '1'          also remove Git, Python and the Visual C++ Runtime, when the MICE installer was
#                                  what installed them (kept otherwise: other programs may use them by now)
#   $env:MICE_NO_BACKUP = '1'      do not copy your own work first: it is gone for good
#   $env:MICE_REPORT = 'x.json'    write the result to a file (the deploy test reads it)
& {
    $ErrorActionPreference = 'Continue'
    $ProgressPreference = 'SilentlyContinue'
    try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }

    $Root = [IO.Path]::GetFullPath($(if ($env:MICE_ROOT) { $env:MICE_ROOT } else { 'C:\MICE' })).TrimEnd('\')
    $Ours = Join-Path $Root 'MICE_system'
    $Manifest = if ($env:MICE_MANIFEST) { $env:MICE_MANIFEST } else { Join-Path $env:LOCALAPPDATA 'MICE\install_manifest.jsonl' }
    $Dry = $env:MICE_DRY -eq '1'
    $script:Done = @(); $script:Left = @(); $script:Backup = ''

    $M = @{
    title   = @{ th = [regex]::Unescape('\u0e25\u0e1a MICE \u0e2d\u0e2d\u0e01\u0e08\u0e32\u0e01\u0e40\u0e04\u0e23\u0e37\u0e48\u0e2d\u0e07\u0e19\u0e35\u0e49 \u0e42\u0e1f\u0e25\u0e40\u0e14\u0e2d\u0e23\u0e4c: {what}'); en = 'Remove MICE from this PC. Folder: {what}' }
    list    = @{ th = [regex]::Unescape('\u0e2a\u0e34\u0e48\u0e07\u0e17\u0e35\u0e48\u0e08\u0e30\u0e25\u0e1a:'); en = 'This will be removed:' }
    none    = @{ th = [regex]::Unescape('\u0e44\u0e21\u0e48\u0e40\u0e08\u0e2d MICE \u0e17\u0e35\u0e48 {what} \u0e44\u0e21\u0e48\u0e21\u0e35\u0e2d\u0e30\u0e44\u0e23\u0e15\u0e49\u0e2d\u0e07\u0e25\u0e1a'); en = 'There is no MICE at {what}, nothing to remove' }
    refuse  = @{ th = [regex]::Unescape('\u0e44\u0e21\u0e48\u0e25\u0e1a: {what}'); en = 'Not removing anything: {what}' }
    dry     = @{ th = [regex]::Unescape('\u0e41\u0e04\u0e48\u0e41\u0e2a\u0e14\u0e07\u0e23\u0e32\u0e22\u0e01\u0e32\u0e23 \u0e22\u0e31\u0e07\u0e44\u0e21\u0e48\u0e44\u0e14\u0e49\u0e25\u0e1a\u0e2d\u0e30\u0e44\u0e23'); en = 'Only a list, nothing was removed' }
    tools   = @{ th = [regex]::Unescape('\u0e42\u0e1b\u0e23\u0e41\u0e01\u0e23\u0e21\u0e17\u0e35\u0e48 MICE \u0e25\u0e07\u0e43\u0e2b\u0e49 \u0e41\u0e25\u0e30\u0e42\u0e1b\u0e23\u0e41\u0e01\u0e23\u0e21\u0e2d\u0e37\u0e48\u0e19\u0e2d\u0e32\u0e08\u0e43\u0e0a\u0e49\u0e2d\u0e22\u0e39\u0e48 \(\u0e1b\u0e01\u0e15\u0e34\u0e40\u0e01\u0e47\u0e1a\u0e44\u0e27\u0e49\): {what}'); en = 'Programs MICE installed that other programs may use by now (normally kept): {what}' }
    ask     = @{ th = [regex]::Unescape('\u0e1e\u0e34\u0e21\u0e1e\u0e4c YES \u0e40\u0e1e\u0e37\u0e48\u0e2d\u0e25\u0e1a MICE, \u0e1e\u0e34\u0e21\u0e1e\u0e4c ALL \u0e40\u0e1e\u0e37\u0e48\u0e2d\u0e25\u0e1a\u0e42\u0e1b\u0e23\u0e41\u0e01\u0e23\u0e21\u0e02\u0e49\u0e32\u0e07\u0e1a\u0e19\u0e14\u0e49\u0e27\u0e22, \u0e01\u0e14 Enter \u0e40\u0e09\u0e22\u0e46 \u0e40\u0e1e\u0e37\u0e48\u0e2d\u0e22\u0e01\u0e40\u0e25\u0e34\u0e01'); en = 'Type YES to remove MICE, ALL to remove those programs too, or just press Enter to cancel' }
    cancel  = @{ th = [regex]::Unescape('\u0e22\u0e01\u0e40\u0e25\u0e34\u0e01\u0e41\u0e25\u0e49\u0e27 \u0e44\u0e21\u0e48\u0e21\u0e35\u0e2d\u0e30\u0e44\u0e23\u0e16\u0e39\u0e01\u0e25\u0e1a'); en = 'Cancelled. Nothing was removed' }
    backup  = @{ th = [regex]::Unescape('\u0e01\u0e33\u0e25\u0e31\u0e07\u0e40\u0e01\u0e47\u0e1a\u0e07\u0e32\u0e19\u0e02\u0e2d\u0e07\u0e04\u0e38\u0e13\u0e44\u0e27\u0e49\u0e17\u0e35\u0e48 {what} \(\u0e21\u0e35\u0e23\u0e2b\u0e31\u0e2a\u0e1c\u0e48\u0e32\u0e19\u0e02\u0e2d\u0e07\u0e23\u0e30\u0e1a\u0e1a\u0e2d\u0e22\u0e39\u0e48\u0e43\u0e19\u0e19\u0e31\u0e49\u0e19\u0e14\u0e49\u0e27\u0e22 \u0e2d\u0e22\u0e48\u0e32\u0e2a\u0e48\u0e07\u0e15\u0e48\u0e2d\)'); en = 'Saving your own work to {what} (it also holds the system passwords, do not pass it on)' }
    nobak   = @{ th = [regex]::Unescape('\u0e40\u0e01\u0e47\u0e1a\u0e07\u0e32\u0e19\u0e02\u0e2d\u0e07\u0e04\u0e38\u0e13\u0e44\u0e21\u0e48\u0e04\u0e23\u0e1a \u0e08\u0e36\u0e07\u0e22\u0e31\u0e07\u0e44\u0e21\u0e48\u0e25\u0e1a\u0e2d\u0e30\u0e44\u0e23: {what}'); en = 'Your own work could not be saved completely, so nothing was removed: {what}' }
    stop    = @{ th = [regex]::Unescape('\u0e01\u0e33\u0e25\u0e31\u0e07\u0e2b\u0e22\u0e38\u0e14\u0e42\u0e1b\u0e23\u0e41\u0e01\u0e23\u0e21\u0e02\u0e2d\u0e07 MICE...'); en = 'Stopping the MICE programs...' }
    remove  = @{ th = [regex]::Unescape('\u0e01\u0e33\u0e25\u0e31\u0e07\u0e25\u0e1a...'); en = 'Removing...' }
    clean   = @{ th = [regex]::Unescape('\u0e25\u0e1a MICE \u0e2b\u0e21\u0e14\u0e41\u0e25\u0e49\u0e27 \u0e15\u0e23\u0e27\u0e08\u0e0b\u0e49\u0e33\u0e41\u0e25\u0e49\u0e27\u0e44\u0e21\u0e48\u0e21\u0e35\u0e2d\u0e30\u0e44\u0e23\u0e40\u0e2b\u0e25\u0e37\u0e2d'); en = 'MICE is removed. Checked again: nothing is left' }
    left    = @{ th = [regex]::Unescape('\u0e22\u0e31\u0e07\u0e40\u0e2b\u0e25\u0e37\u0e2d {what} \u0e2d\u0e22\u0e48\u0e32\u0e07 \u0e23\u0e35\u0e2a\u0e15\u0e32\u0e23\u0e4c\u0e15 Windows \u0e41\u0e25\u0e49\u0e27\u0e23\u0e31\u0e19\u0e04\u0e33\u0e2a\u0e31\u0e48\u0e07\u0e40\u0e14\u0e34\u0e21\u0e2d\u0e35\u0e01\u0e04\u0e23\u0e31\u0e49\u0e07:'); en = '{what} thing(s) are left. Restart Windows and run the same command again:' }
    admin   = @{ th = [regex]::Unescape('\u0e1a\u0e32\u0e07\u0e2d\u0e22\u0e48\u0e32\u0e07\u0e15\u0e49\u0e2d\u0e07\u0e43\u0e0a\u0e49\u0e2a\u0e34\u0e17\u0e18\u0e34\u0e4c\u0e1c\u0e39\u0e49\u0e14\u0e39\u0e41\u0e25: \u0e40\u0e1b\u0e34\u0e14 PowerShell \u0e41\u0e1a\u0e1a Run as administrator \u0e41\u0e25\u0e49\u0e27\u0e23\u0e31\u0e19\u0e2d\u0e35\u0e01\u0e04\u0e23\u0e31\u0e49\u0e07'); en = 'Some of it needs administrator rights: open PowerShell with Run as administrator and run it again' }
    kept    = @{ th = [regex]::Unescape('\u0e40\u0e01\u0e47\u0e1a\u0e44\u0e27\u0e49 \(\u0e16\u0e49\u0e32\u0e08\u0e30\u0e25\u0e1a\u0e14\u0e49\u0e27\u0e22 \u0e15\u0e31\u0e49\u0e07 \$env:MICE_TOOLS=''1'' \u0e41\u0e25\u0e49\u0e27\u0e23\u0e31\u0e19\u0e2d\u0e35\u0e01\u0e04\u0e23\u0e31\u0e49\u0e07\): {what}'); en = 'Kept (to remove them too, set $env:MICE_TOOLS=''1'' and run it again): {what}' }
    }
    function Say([string]$key, [string]$what = '') {
        foreach ($l in 'th', 'en') { Write-Host ('  ' + $M[$key][$l].Replace('{what}', $what)) }
    }

    # ---- what belongs to this install -------------------------------------------------------------------
    function Norm([string]$s) { return $s.Replace('/', '\').ToLowerInvariant() }
    $RootIn = (Norm $Root) + '\'                             # with the backslash: C:\MICE never matches C:\MICE2
    function Test-Inside([string]$s) {
        if (-not $s) { return $false }
        $n = Norm $s
        return $n.Contains($RootIn) -or $n.Trim('"', ' ') -eq (Norm $Root)
    }
    function Get-Rows {
        if (-not (Test-Path -LiteralPath $Manifest)) { return }
        foreach ($line in [IO.File]::ReadAllLines($Manifest)) {
            try { $r = ConvertFrom-Json $line -ErrorAction Stop } catch { continue }
            if ($r.root -and (Norm ([IO.Path]::GetFullPath($r.root).TrimEnd('\'))) -eq (Norm $Root)) { $r }
        }
    }
    $Rows = @(Get-Rows)

    # Never a folder that is more than an install: a drive, Windows, the user's own folder, or a developer's copy of the code.
    function Get-Refusal {
        if ($Root.Length -lt 4) { return "$Root is a whole drive" }
        foreach ($p in $env:USERPROFILE, $env:SystemRoot, $env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:ProgramData, $env:LOCALAPPDATA, $env:APPDATA,
                       [Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('MyDocuments')) {
            if ($p -and ((Norm $p) + '\').StartsWith($RootIn)) { return "$Root holds $p" }
        }
        if (-not (Test-Path -LiteralPath $Root)) { return '' }
        $git = Join-Path $Ours '.git'
        if (Test-Path -LiteralPath $git) {
            $isDir = Test-Path -LiteralPath $git -PathType Container
            $trees = @(Get-ChildItem -LiteralPath (Join-Path $git 'worktrees') -Force -ErrorAction SilentlyContinue).Count
            $listed = @($Rows | Where-Object { $_.kind -eq 'folder' -and ((Norm $_.path) -eq (Norm $Ours) -or (Norm $_.path) -eq (Norm $Root)) }).Count
            # the installer clones with --depth 1 (.git\shallow); a full clone with no line in the list is somebody's working copy
            if (-not $isDir -or $trees -or (-not $listed -and -not (Test-Path -LiteralPath (Join-Path $git 'shallow')))) {
                return "$Ours is a developer's working copy, not an install"
            }
        }
        if (-not $Rows.Count -and -not (Test-Path -LiteralPath (Join-Path $Ours 'tools\install_MICE.py'))) { return "$Root is not a MICE folder" }
        return ''
    }

    function Get-Folders {
        $out = @()
        $mine = @($Rows | Where-Object { $_.kind -eq 'folder' } | ForEach-Object { $_.path })
        if ($mine | Where-Object { (Norm $_) -eq (Norm $Root) }) {
            $out += $Root
        } else {                                             # the folder was there before MICE: only our own things inside it
            $out += @($mine | Where-Object { Test-Inside $_ })
            if (-not $mine.Count -or ($Rows | Where-Object { $_.kind -eq 'legacy' })) {    # installed before there was a list: the names come from its own settings
                $names = @('MICE_system', '.tools')
                $cfg = Join-Path $Ours 'config\install.json'
                if (Test-Path -LiteralPath $cfg) {
                    foreach ($m in [regex]::Matches([IO.File]::ReadAllText($cfg), '"(?:folder|appFolder)"\s*:\s*"([^"./\\][^"/\\]*)')) { $names += $m.Groups[1].Value }
                }
                $known = @('pip', 'npm', 'uv')               # "folder" of the caches, not of an app
                $out += @($names | Select-Object -Unique | Where-Object { $known -notcontains $_ } | ForEach-Object { Join-Path $Root $_ })
            }
        }
        $out += @($mine | Where-Object { -not (Test-Inside $_) })                          # models and the like in the user's own folder
        return @($out | Select-Object -Unique | Where-Object { Test-Path -LiteralPath $_ })
    }
    function Get-Files {
        $f = @($Rows | Where-Object { $_.kind -eq 'file' } | ForEach-Object { $_.path })
        $f += (Join-Path $Root 'Update MICE.bat'), (Join-Path $Root 'Uninstall MICE.bat')
        return @($f | Select-Object -Unique | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf })
    }
    function Get-Tasks {
        return @(Get-ScheduledTask -ErrorAction SilentlyContinue | Where-Object {
            $hit = $false
            foreach ($a in $_.Actions) { if ((Test-Inside "$($a.Execute)") -or (Test-Inside "$($a.Arguments)") -or (Test-Inside "$($a.WorkingDirectory)")) { $hit = $true } }
            $hit })
    }
    function Get-Shortcuts {
        $sh = New-Object -ComObject WScript.Shell
        $dirs = @('Desktop', 'CommonDesktopDirectory', 'Startup', 'CommonStartup', 'Programs', 'CommonPrograms' | ForEach-Object { [Environment]::GetFolderPath($_) })
        if ($env:MICE_SHORTCUT_DIR) { $dirs = @($env:MICE_SHORTCUT_DIR) }                  # tests
        $out = @()
        foreach ($f in @($dirs | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -Unique |
                         ForEach-Object { Get-ChildItem -LiteralPath $_ -Filter '*.lnk' -File -Recurse -Depth 2 -ErrorAction SilentlyContinue })) {
            try { $l = $sh.CreateShortcut($f.FullName) } catch { continue }
            if ((Test-Inside $l.TargetPath) -or (Test-Inside $l.Arguments)) { $out += $f.FullName }
        }
        return @($out | Select-Object -Unique)
    }
    function Get-Running {
        # a program file inside the folder, or a script runner working on a file in it; never this window or what started it
        $all = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue)
        $parent = @{}; foreach ($p in $all) { $parent[[int]$p.ProcessId] = [int]$p.ParentProcessId }
        $skip = @{}; $id = $PID; while ($id -and -not $skip.ContainsKey($id)) { $skip[$id] = 1; $id = $parent[$id] }
        return @($all | Where-Object { -not $skip.ContainsKey([int]$_.ProcessId) -and ((Test-Inside $_.ExecutablePath) -or
            ($_.Name -match '^(pythonw?|py|node|uv|cmd|powershell|wscript|cscript|ollama.*|git|ssh)\.exe$' -and (Test-Inside $_.CommandLine))) })
    }
    # MICE_FW_KEY: the QC check points this away from the real rules, or a PC with MICE installed fails it
    $FwKey = if ($env:MICE_FW_KEY) { $env:MICE_FW_KEY } else { 'HKLM:\SYSTEM\CurrentControlSet\Services\SharedAccess\Parameters\FirewallPolicy\FirewallRules' }
    function Get-FirewallNames {
        $item = Get-Item $FwKey -ErrorAction SilentlyContinue
        if (-not $item) { return @() }
        # MICE-LAN = the one port-based rule the installer makes (tools/installer/firewall.py); the others follow a program inside our folder
        return @($item.GetValueNames() | Where-Object { $_ -eq 'MICE-LAN' -or ("$($item.GetValue($_))" -match '\|App=([^|]+)' -and (Test-Inside $Matches[1])) })
    }
    # "Allow Python on the network?" makes a rule for the Python the hub's own one starts, which is outside our folder.
    # It goes only when that Python goes: rules for a program that is no longer there.
    $PyHome = ''
    $venv = Join-Path $Ours '.local\venv\pyvenv.cfg'
    if ((Test-Path -LiteralPath $venv) -and ([IO.File]::ReadAllText($venv) -match '(?m)^home\s*=\s*(.+?)\s*$')) { $PyHome = $Matches[1] }
    function Remove-DeadPythonRules {
        if (-not $PyHome -or (Test-Path -LiteralPath (Join-Path $PyHome 'python.exe'))) { return }
        $item = Get-Item $FwKey -ErrorAction SilentlyContinue
        if ($item) {
            foreach ($n in @($item.GetValueNames() | Where-Object { "$($item.GetValue($_))" -match '\|App=([^|]+)' -and (Norm ([Environment]::ExpandEnvironmentVariables($Matches[1]))).StartsWith((Norm $PyHome) + '\') })) {
                Remove-NetFirewallRule -Name $n -ErrorAction SilentlyContinue; $script:Done += "firewall $n"
            }
        }
        if ((Test-Path -LiteralPath $PyHome) -and (Norm $PyHome) -match '\\appdata\\local\\programs\\python\\python\d+$') {
            Remove-Tree $PyHome
        }
        Remove-EmptyUp (Split-Path $PyHome -Parent)
    }
    function Get-PathEntries {
        return @("$([Environment]::GetEnvironmentVariable('Path', 'User'))" -split ';' | Where-Object { Test-Inside $_ })
    }
    function Get-Reg([string]$key) { return Get-Item ("Registry::" + ($key -replace '^HKCU', 'HKEY_CURRENT_USER' -replace '^HKLM', 'HKEY_LOCAL_MACHINE')) -ErrorAction SilentlyContinue }
    function Get-Tools { return @($Rows | Where-Object { $_.kind -eq 'program' -and (Get-Reg $_.key) }) }
    function Get-ComDlls { return @($Rows | Where-Object { $_.kind -eq 'com_dll' -and $_.path -and (Test-Path -LiteralPath $_.path -PathType Leaf) }) }

    function Find-All {
        $o = @()
        foreach ($p in (Get-Running))       { $o += [pscustomobject]@{ kind = 'running'; what = "$($p.Name) ($($p.ProcessId))" } }
        foreach ($x in (Get-Tasks))         { $o += [pscustomobject]@{ kind = 'auto-start'; what = $x.TaskName } }
        foreach ($x in (Get-Shortcuts))     { $o += [pscustomobject]@{ kind = 'shortcut'; what = $x } }
        foreach ($x in (Get-FirewallNames)) { $o += [pscustomobject]@{ kind = 'firewall'; what = $x } }
        foreach ($x in (Get-ComDlls))       { $o += [pscustomobject]@{ kind = 'driver'; what = $x.path } }
        foreach ($x in (Get-PathEntries))   { $o += [pscustomobject]@{ kind = 'PATH'; what = $x } }
        foreach ($x in (Get-Folders))       { $o += [pscustomobject]@{ kind = 'folder'; what = $x } }
        foreach ($x in (Get-Files))         { $o += [pscustomobject]@{ kind = 'file'; what = $x } }
        return $o
    }

    # ---- saving the person's own work ----------------------------------------------------------------------
    # Not a list of names: in a git copy it is what git did not bring (changed or new files), in any other folder everything.
    # What can be downloaded or built again is left out.
    $SkipDirs = 'node_modules', '.venv', 'venv', '__pycache__', 'ollama', 'ollama-models', 'node', 'node24', 'downloads', 'cache', 'tmp', 'logs', '.git', 'dist', '.vite', 'tts_cache', '.tools'
    $SkipExt = '\.(gguf|onnx|safetensors|whl|pyc|pyd|dll|exe|log)$'
    $SkipOwn = '\\\.local\\(install_[^\\]*|friend_[^\\]*\.stamp|hardware\\.*)$'      # what the installer noted for itself
    function Save-Work([string]$dest) {
        $git = (Get-Command git -ErrorAction SilentlyContinue).Source
        if (-not $git) { $git = @("$Root\.tools\git\cmd\git.exe", "$env:ProgramFiles\Git\cmd\git.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1 }
        $bad = @(); $n = 0
        $x = @(); foreach ($d in $SkipDirs) { $x += '-x', $d }
        $queue = @(Get-Folders | Where-Object { Test-Inside "$_\" })
        $repos = @()
        foreach ($f in $queue) {                             # a git copy is the folder itself or up to three levels down (Photobooth\Dummy\app)
            if (Test-Path -LiteralPath "$f\.git") { $repos += $f }
            else { $repos += @(Get-ChildItem -LiteralPath $f -Directory -Force -Recurse -Depth 3 -Filter '.git' -ErrorAction SilentlyContinue | ForEach-Object { Split-Path $_.FullName -Parent } |
                               Where-Object { $_ -notmatch '\\(node_modules|\.venv|venv|\.tools)(\\|$)' }) }
        }
        $repos = @($repos | Select-Object -Unique)
        $files = @()
        if ($git) {
            foreach ($r in $repos) {
                $files += @(& $git -c safe.directory=* -c core.quotepath=off -C $r ls-files -m -o $x 2>$null | Where-Object { $_ } | ForEach-Object { Join-Path $r $_.Replace('/', '\') })
            }
        } else { $repos = @() }
        foreach ($f in $queue) {                             # everything that is not in a git copy
            $stack = New-Object Collections.Stack; $stack.Push($f)
            while ($stack.Count) {
                $d = $stack.Pop()
                if ($repos -contains $d) { continue }
                foreach ($c in @(Get-ChildItem -LiteralPath $d -Force -ErrorAction SilentlyContinue)) {
                    if ($c.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
                    if ($c.PSIsContainer) { if ($SkipDirs -notcontains $c.Name) { $stack.Push($c.FullName) } } else { $files += $c.FullName }
                }
            }
        }
        $files = @($files | Select-Object -Unique | Where-Object { $_ -notmatch $SkipExt -and $_ -notmatch $SkipOwn -and (Test-Path -LiteralPath $_ -PathType Leaf) -and $_ -notmatch '\\(Update|Uninstall) MICE\.bat$' })
        if (-not $files.Count) { return @() }
        $script:Backup = $dest
        Say 'backup' $dest
        foreach ($f in $files) {
            $to = Join-Path $dest $f.Substring($Root.Length + 1)
            try {
                [IO.Directory]::CreateDirectory((Split-Path $to -Parent)) | Out-Null
                [IO.File]::Copy($f, $to, $true); $n++
            } catch { $bad += $f }
        }
        $script:Saved = $n
        return $bad
    }

    # ---- taking it away ------------------------------------------------------------------------------------
    function Stop-Ours {
        $run = @(Get-Running)
        $sup = $run | Where-Object { $_.CommandLine -match 'supervisor\.py' } | Select-Object -First 1
        $py = Join-Path $Ours '.local\venv\Scripts\python.exe'
        if ($sup -and (Test-Path -LiteralPath $py)) {         # politely first, and only OUR supervisor: another install may run on the default port
            $a = @((Join-Path $Ours 'main_python\supervisor.py'), '--stop')
            if ($sup.CommandLine -match '--port[ =](\d+)') { $a += '--port', $Matches[1] }
            try { & $py $a 2>$null | Out-Null } catch { }
            for ($i = 0; $i -lt 20 -and @(Get-Running).Count; $i++) { Start-Sleep -Milliseconds 500 }
        }
        for ($i = 0; $i -lt 5; $i++) {
            $run = @(Get-Running)
            if (-not $run.Count) { break }
            foreach ($p in $run) { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }
            Start-Sleep -Milliseconds 700
        }
    }
    function Remove-Tree([string]$p) {
        for ($i = 0; $i -lt 5 -and (Test-Path -LiteralPath $p); $i++) {
            if ($i) { Stop-Ours; Start-Sleep -Seconds $i }
            # rd with \\?\ : long node_modules paths and read-only git files, and a link inside is unlinked, never followed
            cmd.exe /d /c "rd /s /q `"\\?\$p`"" 2>$null | Out-Null
        }
    }
    function Remove-EmptyUp([string]$p) {                     # .cache\huggingface\hub -> .cache : only while empty, never above the user's folder
        while ($p -and (Norm $p).StartsWith((Norm $env:USERPROFILE) + '\') -and (Test-Path -LiteralPath $p) -and
               -not @(Get-ChildItem -LiteralPath $p -Force -ErrorAction SilentlyContinue).Count) {
            [IO.Directory]::Delete($p); $p = Split-Path $p -Parent
        }
    }
    function Restore-Power {
        foreach ($r in @($Rows | Where-Object { $_.kind -eq 'power' })) {
            $hex = [regex]::Matches((powercfg /query SCHEME_CURRENT $r.sub $r.item | Out-String), '0x([0-9a-fA-F]{8})\b')
            if ($hex.Count -lt 2) { continue }
            $now = [Convert]::ToInt64($hex[$hex.Count - 2].Groups[1].Value, 16)
            if ($now -ne [int64]$r.set) { continue }           # changed by somebody since: theirs stays
            powercfg /setacvalueindex SCHEME_CURRENT $r.sub $r.item $r.before | Out-Null
            powercfg /setactive SCHEME_CURRENT | Out-Null
            $script:Done += "power $($r.setting)"
        }
    }
    function Remove-Caches {
        foreach ($r in @($Rows | Where-Object { $_.kind -eq 'cache' -and (Test-Path -LiteralPath $_.path) })) {
            if (@(Get-ChildItem -Path (Join-Path $r.path $r.keepIf) -Force -ErrorAction SilentlyContinue).Count) { continue }
            Remove-Tree $r.path; $script:Done += "cache $($r.path)"
            Remove-EmptyUp (Split-Path $r.path -Parent)
        }
    }
    function Remove-Tools {
        foreach ($r in (Get-Tools)) {
            $k = Get-Reg $r.key
            if (-not $k) { continue }                          # went together with another one
            $cmd = $k.GetValue('QuietUninstallString')
            if (-not $cmd) { $cmd = "$($k.GetValue('UninstallString'))" }
            if ($cmd -match 'msiexec' -and $cmd -match '(\{[0-9A-Fa-f\-]+\})') { $cmd = "msiexec.exe /x $($Matches[1]) /qn /norestart" }
            elseif ($cmd -match 'unins\d+\.exe') { $cmd = ($cmd -replace '(?i)/(VERY)?SILENT', '').Trim() + ' /VERYSILENT /SUPPRESSMSGBOXES /NORESTART' }
            elseif ($cmd -match '(?i)/uninstall') {
                if ($cmd -notmatch '(?i)/quiet') { $cmd = "$cmd /quiet" }
                if ($cmd -notmatch '(?i)/norestart') { $cmd = "$cmd /norestart" }
            }
            elseif ($cmd -match '(?i)^\s*winget\b' -and $cmd -notmatch '(?i)--silent') { $cmd = "$cmd --silent --disable-interactivity --accept-source-agreements" }
            if (-not $cmd) { continue }
            Write-Host "    - $($r.name)"
            # Start-Process avoids PowerShell pipe hangs when an uninstaller spawns a detached child
            try {
                if ($cmd -match '(?i)^\s*winget(?:\.exe)?\s+(.+)$') {
                    $wingetArgs = $Matches[1]
                    $winget = Get-Command winget.exe -CommandType Application -ErrorAction Stop
                    $process = Start-Process $winget.Source -ArgumentList $wingetArgs -PassThru -NoNewWindow -ErrorAction Stop
                } else {
                    $process = Start-Process cmd.exe -ArgumentList '/d', '/c', "`"$cmd`"" -PassThru -NoNewWindow -ErrorAction Stop
                }
                if (-not $process.WaitForExit(600000)) {
                    $script:Left += "program $($r.name)"
                    break
                }
            } catch {
                $script:Left += "program $($r.name)"
                break
            }
            for ($i = 0; $i -lt 60 -and (Get-Reg $r.key); $i++) { Start-Sleep -Seconds 1 }   # some uninstallers hand over to a copy of themselves
            if (Get-Reg $r.key) { $script:Left += "program $($r.name)" } else { $script:Done += "program $($r.name)" }
        }
    }
    function Clear-List([bool]$keepPrograms) {
        if (-not (Test-Path -LiteralPath $Manifest)) { return }
        $keep = @()
        foreach ($line in [IO.File]::ReadAllLines($Manifest)) {
            try { $r = ConvertFrom-Json $line -ErrorAction Stop } catch { continue }
            $mine = $r.root -and (Norm ([IO.Path]::GetFullPath($r.root).TrimEnd('\'))) -eq (Norm $Root)
            if (-not $mine -or ($keepPrograms -and $r.kind -eq 'program' -and (Get-Reg $r.key))) { $keep += $line }
        }
        if ($keep.Count) { [IO.File]::WriteAllText($Manifest, ($keep -join "`n") + "`n", (New-Object Text.UTF8Encoding $false)); return }
        Remove-Item -Force -LiteralPath $Manifest -ErrorAction SilentlyContinue
        $dir = Split-Path $Manifest -Parent
        if (-not @(Get-ChildItem -LiteralPath $dir -Force -ErrorAction SilentlyContinue).Count) { Remove-Item -Force -LiteralPath $dir -ErrorAction SilentlyContinue }
    }
    function Write-Report([string]$result) {
        $global:LASTEXITCODE = @{ clean = 0; none = 0; dry = 0; cancel = 2; refused = 3; nobackup = 4; left = 1 }[$result]
        if (-not $env:MICE_REPORT) { return }
        $o = [ordered]@{ result = $result; root = $Root; found = @($found | Where-Object { $_ } | ForEach-Object { "$($_.kind) $($_.what)" }); removed = @($script:Done); left = @($script:Left)
                         tools = @(Get-Tools | ForEach-Object { $_.name }); backup = $script:Backup; saved = [int]$script:Saved }
        [IO.File]::WriteAllText($env:MICE_REPORT, (ConvertTo-Json $o -Depth 4), (New-Object Text.UTF8Encoding $false))
    }

    # ---- one run -----------------------------------------------------------------------------------------------
    Write-Host ''
    Say 'title' $Root
    if (Test-Inside "$((Get-Location).Path)\") { Set-Location $env:SystemRoot }                               # a window standing in the folder would hold it
    $why = Get-Refusal
    if ($why) { Say 'refuse' $why; Write-Report 'refused'; return }
    $found = @(Find-All)
    $tools = @(Get-Tools)
    $all = $env:MICE_TOOLS -eq '1'
    if (-not $found.Count -and -not $Rows.Count) { Say 'none' $Root; Write-Report 'none'; return }
    Say 'list'
    foreach ($f in $found) { Write-Host ("    - {0,-11} {1}" -f $f.kind, $f.what) }
    if ($tools.Count) { Say 'tools' (($tools | ForEach-Object { $_.name }) -join ', ') }
    if ($Dry) { Say 'dry'; Write-Report 'dry'; return }
    if ($env:MICE_YES -ne '1') {
        Say 'ask'
        $ans = "$(Read-Host '  YES / ALL')".Trim()
        if ($ans -ceq 'ALL') { $all = $true } elseif ($ans -cne 'YES') { Say 'cancel'; Write-Report 'cancel'; return }
    }
    # 1. the auto-start first, or Windows starts the hub again while it is being removed
    foreach ($x in (Get-Tasks)) {
        Stop-ScheduledTask -TaskName $x.TaskName -TaskPath $x.TaskPath -ErrorAction SilentlyContinue
        Unregister-ScheduledTask -TaskName $x.TaskName -TaskPath $x.TaskPath -Confirm:$false -ErrorAction SilentlyContinue
        if (Get-ScheduledTask -TaskName $x.TaskName -TaskPath $x.TaskPath -ErrorAction SilentlyContinue) {
            # a power-on task was made with Windows' "Yes" window, so removing it needs one too
            $cmd = "Unregister-ScheduledTask -TaskName '{0}' -TaskPath '{1}' -Confirm:`$false" -f [Management.Automation.Language.CodeGeneration]::EscapeSingleQuotedStringContent($x.TaskName), [Management.Automation.Language.CodeGeneration]::EscapeSingleQuotedStringContent($x.TaskPath)
            $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cmd))
            try { Start-Process powershell -Verb RunAs -WindowStyle Hidden -Wait -ArgumentList '-NoProfile', '-EncodedCommand', $enc } catch {}
        }
        if (Get-ScheduledTask -TaskName $x.TaskName -TaskPath $x.TaskPath -ErrorAction SilentlyContinue) {
            Write-Warning "Auto-start '$($x.TaskName)' is still there (Windows did not allow removing it)."
        } else { $script:Done += "auto-start $($x.TaskName)" }
    }
    Say 'stop'
    Stop-Ours
    # 2. the person's own work, with every program stopped so a database is complete
    if ($env:MICE_NO_BACKUP -ne '1') {
        $base = if ($env:MICE_BACKUP_DIR) { $env:MICE_BACKUP_DIR } else { [Environment]::GetFolderPath('MyDocuments') }
        $bad = @(Save-Work (Join-Path $base ('MICE-backup-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))))
        if ($bad.Count) { Say 'nobak' (($bad | Select-Object -First 5) -join ', '); $script:Left = @($bad); Write-Report 'nobackup'; return }
    }
    # 3. everything else
    Say 'remove'
    foreach ($x in (Get-Shortcuts)) { Remove-Item -Force -LiteralPath $x -ErrorAction SilentlyContinue; $script:Done += "shortcut $x" }
    foreach ($x in (Get-FirewallNames)) { Remove-NetFirewallRule -Name $x -ErrorAction SilentlyContinue; $script:Done += "firewall $x" }
    foreach ($x in (Get-ComDlls)) {
        try {
            $isAdminNow = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
            if ($isAdminNow) {
                $p = Start-Process -FilePath 'regsvr32.exe' -ArgumentList @('/u', '/s', $x.path) -WindowStyle Hidden -Wait -PassThru -ErrorAction Stop
            } else {
                $p = Start-Process -FilePath 'regsvr32.exe' -ArgumentList @('/u', '/s', $x.path) -Verb RunAs -WindowStyle Hidden -Wait -PassThru -ErrorAction Stop
            }
            if ($p.ExitCode -eq 0) {
                Remove-Item -Force -LiteralPath $x.path -ErrorAction SilentlyContinue
                $script:Done += "driver $($x.path)"
            }
        } catch { }
    }
    $gone = @(Get-PathEntries)
    if ($gone.Count) {
        $k = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)     # raw value: %USERPROFILE% in the other entries stays as it is
        $raw = "$($k.GetValue('Path', '', 'DoNotExpandEnvironmentNames'))" -split ';' | Where-Object { -not (Test-Inside ([Environment]::ExpandEnvironmentVariables($_))) }
        $k.SetValue('Path', ($raw -join ';'), $k.GetValueKind('Path')); $k.Close()
        $script:Done += $gone | ForEach-Object { "PATH $_" }
    }
    foreach ($x in (Get-Files)) { Remove-Item -Force -LiteralPath $x -ErrorAction SilentlyContinue; $script:Done += "file $x" }
    foreach ($x in (Get-Folders)) {
        Remove-Tree $x; $script:Done += "folder $x"
        if (-not (Test-Inside $x)) { Remove-EmptyUp (Split-Path $x -Parent) }
    }
    if ((Test-Path -LiteralPath $Root) -and -not @(Get-ChildItem -LiteralPath $Root -Force -ErrorAction SilentlyContinue).Count) { [IO.Directory]::Delete($Root) }
    Remove-Caches
    if ($all) { Remove-Tools; Remove-DeadPythonRules }
    # restore sleep/screen timeouts last so an idle PC cannot fall asleep while Remove-Tools is still running (2026-12-03)
    Restore-Power

    # 4. look again
    $script:Left += @(Find-All | ForEach-Object { "$($_.kind) $($_.what)" })
    if ($script:Left.Count) {
        Say 'left' $script:Left.Count
        foreach ($l in $script:Left) { Write-Host "    - $l" }
        $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
        if (-not $isAdmin) { Say 'admin' }
        Write-Report 'left'; return
    }
    Clear-List (-not $all)
    Say 'clean'
    $tools = @(Get-Tools)
    if ($tools.Count) { Say 'kept' (($tools | ForEach-Object { $_.name }) -join ', ') }
    Write-Report 'clean'
}
