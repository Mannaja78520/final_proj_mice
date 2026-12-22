# MICE one-command installer (bootstrap). ASCII only on purpose: Thai text is written as
# \uXXXX escapes so it survives `irm | iex` and any file encoding.
#
#   irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/install.ps1 | iex
#
# What it does: checks the internet, makes sure Git and Python 3.13 exist (winget, else a
# direct download), gets the MICE program into <root>\MICE_system, then hands over to
# tools\install_MICE.py which does everything else in plain language. Safe to run again.
# Options are environment variables set BEFORE the command (iex cannot take parameters):
#   $env:MICE_ROOT = 'D:\MICE'        install folder (default C:\MICE)
#   $env:MICE_BRANCH = 'main'         which version of the program
#   $env:MICE_ARGS = '--lang en'      extra options for tools\install_MICE.py
#   $env:MICE_PROFILE = 'nvidia'      kind of PC: nvidia, amd, intel-nuc, amd-apu, cpu, or auto (without it a person is asked,
#                                     with the PC's own kind suggested; nobody there = auto)
& {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'            # Invoke-WebRequest is 10x faster without its bar
    try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch { }
    try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }
    $env:PYTHONUTF8 = '1'

    $Repo   = 'Mannaja78520/final_proj_mice'
    $Branch = if ($env:MICE_BRANCH) { $env:MICE_BRANCH } else { 'main' }
    $Root   = if ($env:MICE_ROOT) { $env:MICE_ROOT } else { 'C:\MICE' }
    $Ours   = Join-Path $Root 'MICE_system'
    $PyUrl  = 'https://www.python.org/ftp/python/3.13.12/python-3.13.12-amd64.exe'

    $M = @{
    intro = @{ th = [regex]::Unescape('\u0e01\u0e33\u0e25\u0e31\u0e07\u0e40\u0e15\u0e23\u0e35\u0e22\u0e21\u0e15\u0e34\u0e14\u0e15\u0e31\u0e49\u0e07 MICE \u0e1a\u0e19\u0e40\u0e04\u0e23\u0e37\u0e48\u0e2d\u0e07\u0e19\u0e35\u0e49...'); en = 'Getting ready to install MICE on this PC...' }
    net = @{ th = [regex]::Unescape('\u0e44\u0e21\u0e48\u0e21\u0e35\u0e2d\u0e34\u0e19\u0e40\u0e17\u0e2d\u0e23\u0e4c\u0e40\u0e19\u0e47\u0e15: \u0e15\u0e48\u0e2d\u0e2a\u0e32\u0e22\u0e2b\u0e23\u0e37\u0e2d WiFi \u0e41\u0e25\u0e49\u0e27\u0e23\u0e31\u0e19\u0e04\u0e33\u0e2a\u0e31\u0e48\u0e07\u0e40\u0e14\u0e34\u0e21\u0e2d\u0e35\u0e01\u0e04\u0e23\u0e31\u0e49\u0e07 \u0e22\u0e31\u0e07\u0e44\u0e21\u0e48\u0e21\u0e35\u0e2d\u0e30\u0e44\u0e23\u0e16\u0e39\u0e01\u0e40\u0e1b\u0e25\u0e35\u0e48\u0e22\u0e19'); en = 'There is no internet: connect a cable or WiFi and run the same command again. Nothing has been changed' }
    tools = @{ th = [regex]::Unescape('\u0e01\u0e33\u0e25\u0e31\u0e07\u0e15\u0e34\u0e14\u0e15\u0e31\u0e49\u0e07\u0e40\u0e04\u0e23\u0e37\u0e48\u0e2d\u0e07\u0e21\u0e37\u0e2d\u0e17\u0e35\u0e48\u0e15\u0e49\u0e2d\u0e07\u0e43\u0e0a\u0e49 ({what}) \u0e16\u0e49\u0e32\u0e21\u0e35\u0e2b\u0e19\u0e49\u0e32\u0e15\u0e48\u0e32\u0e07\u0e16\u0e32\u0e21\u0e2a\u0e34\u0e17\u0e18\u0e34\u0e4c \u0e43\u0e2b\u0e49\u0e01\u0e14\u0e43\u0e0a\u0e48 (Yes)'); en = 'Installing the tools needed ({what}). If a window asks for permission, press Yes' }
    code = @{ th = [regex]::Unescape('\u0e01\u0e33\u0e25\u0e31\u0e07\u0e14\u0e32\u0e27\u0e19\u0e4c\u0e42\u0e2b\u0e25\u0e14\u0e42\u0e1b\u0e23\u0e41\u0e01\u0e23\u0e21 MICE...'); en = 'Downloading the MICE program...' }
    nogit = @{ th = [regex]::Unescape('\u0e15\u0e34\u0e14\u0e15\u0e31\u0e49\u0e07 Git \u0e44\u0e21\u0e48\u0e44\u0e14\u0e49 \u0e08\u0e30\u0e14\u0e32\u0e27\u0e19\u0e4c\u0e42\u0e2b\u0e25\u0e14\u0e41\u0e1a\u0e1a\u0e44\u0e1f\u0e25\u0e4c zip \u0e41\u0e17\u0e19 (\u0e2d\u0e31\u0e1b\u0e40\u0e14\u0e15\u0e2d\u0e31\u0e15\u0e42\u0e19\u0e21\u0e31\u0e15\u0e34\u0e08\u0e30\u0e43\u0e0a\u0e49\u0e44\u0e21\u0e48\u0e44\u0e14\u0e49)'); en = 'Git could not be installed, using a zip download instead (automatic update will not work)' }
    nopy = @{ th = [regex]::Unescape('\u0e15\u0e34\u0e14\u0e15\u0e31\u0e49\u0e07 Python \u0e44\u0e21\u0e48\u0e2a\u0e33\u0e40\u0e23\u0e47\u0e08 \u0e25\u0e2d\u0e07\u0e23\u0e31\u0e19\u0e04\u0e33\u0e2a\u0e31\u0e48\u0e07\u0e40\u0e14\u0e34\u0e21\u0e2d\u0e35\u0e01\u0e04\u0e23\u0e31\u0e49\u0e07 \u0e2b\u0e23\u0e37\u0e2d\u0e15\u0e34\u0e14\u0e15\u0e31\u0e49\u0e07 Python 3.13 \u0e40\u0e2d\u0e07 \u0e41\u0e25\u0e49\u0e27\u0e23\u0e31\u0e19\u0e2d\u0e35\u0e01\u0e04\u0e23\u0e31\u0e49\u0e07'); en = 'Python could not be installed. Run the same command again, or install Python 3.13 yourself and run it again' }
    go = @{ th = [regex]::Unescape('\u0e44\u0e14\u0e49\u0e40\u0e04\u0e23\u0e37\u0e48\u0e2d\u0e07\u0e21\u0e37\u0e2d\u0e04\u0e23\u0e1a\u0e41\u0e25\u0e49\u0e27 \u0e01\u0e33\u0e25\u0e31\u0e07\u0e40\u0e23\u0e34\u0e48\u0e21\u0e15\u0e34\u0e14\u0e15\u0e31\u0e49\u0e07\u0e08\u0e23\u0e34\u0e07...'); en = 'All tools are ready, starting the real install...' }
    fail = @{ th = [regex]::Unescape('\u0e15\u0e34\u0e14\u0e15\u0e31\u0e49\u0e07\u0e44\u0e21\u0e48\u0e2a\u0e33\u0e40\u0e23\u0e47\u0e08 \u0e41\u0e15\u0e48\u0e44\u0e21\u0e48\u0e21\u0e35\u0e2d\u0e30\u0e44\u0e23\u0e40\u0e2a\u0e35\u0e22: \u0e23\u0e31\u0e19\u0e04\u0e33\u0e2a\u0e31\u0e48\u0e07\u0e40\u0e14\u0e34\u0e21\u0e2d\u0e35\u0e01\u0e04\u0e23\u0e31\u0e49\u0e07\u0e44\u0e14\u0e49\u0e40\u0e25\u0e22 \u0e21\u0e31\u0e19\u0e08\u0e30\u0e17\u0e33\u0e15\u0e48\u0e2d\u0e08\u0e32\u0e01\u0e17\u0e35\u0e48\u0e04\u0e49\u0e32\u0e07'); en = 'The install did not finish, but nothing is broken: run the same command again, it continues where it stopped' }
    }

    function Say([string]$key, [string]$what = '') {
        foreach ($l in 'th', 'en') { Write-Host ('  ' + ($M[$key][$l] -replace '\{what\}', $what)) }
    }
    function Refresh-Path {
        $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
    }
    # A new PC sleeps after 15 minutes without a key press; on a slow line the tools alone take 30 (test PC, 2026-12-03).
    # Awake only while this runs; the installer's own step sets it for good later.
    function Keep-Awake([bool]$on) {
        try {
            if (-not ('MiceAwakeApi' -as [type])) {
                Add-Type -Name MiceAwakeApi -Namespace '' -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);' | Out-Null
            }
            [void][MiceAwakeApi]::SetThreadExecutionState($(if ($on) { [uint32]2147483649 } else { [uint32]2147483648 }))
        } catch { }
    }
    # MICE is written in capitals (Meetings, Incentives, Conferences, Exhibitions). Windows ignores case, so an
    # older C:\Mice\mice_system keeps working; only its written name changes, through a temporary name.
    function Test-Cased([string]$path) {
        if (-not (Test-Path -LiteralPath $path)) { return $true }
        $leaf = Split-Path $path -Leaf
        $real = Get-ChildItem -LiteralPath (Split-Path $path -Parent) -Force | Where-Object { $_.Name -eq $leaf } | Select-Object -First 1
        return (-not $real) -or ($real.Name -ceq $leaf)
    }
    function Rename-Cased([string]$path) {
        if (Test-Cased $path) { return }
        $parent = Split-Path $path -Parent
        $leaf = Split-Path $path -Leaf
        $tmp = "$leaf.rename-tmp"
        try {
            Rename-Item -LiteralPath $path -NewName $tmp -ErrorAction Stop
            Rename-Item -LiteralPath (Join-Path $parent $tmp) -NewName $leaf -ErrorAction Stop
        } catch {
            if (Test-Path -LiteralPath (Join-Path $parent $tmp)) { Rename-Item -LiteralPath (Join-Path $parent $tmp) -NewName $leaf }
            Write-Host "  (the folder $path is in use, its name stays as before; close programs using it and run again)"
        }
    }
    function Stop-Mice([string]$root, [string]$ours) {
        $py  = Join-Path $ours '.local\venv\Scripts\python.exe'
        $sup = Join-Path $ours 'main_python\supervisor.py'
        if ((Test-Path $py) -and (Test-Path $sup)) { try { & $py $sup --stop 2>$null | Out-Null } catch { }; Start-Sleep -Seconds 3 }
        $under = $root.TrimEnd('\').ToLowerInvariant() + '\'
        Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
            $_.ProcessId -ne $PID -and (($_.ExecutablePath -and $_.ExecutablePath.ToLowerInvariant().StartsWith($under)) -or
                ($_.Name -match '^(python|pythonw|node|ollama)' -and $_.CommandLine -and $_.CommandLine.ToLowerInvariant().Contains($under)))
        } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
        Start-Sleep -Seconds 2
    }
    function Run-Quiet([string]$exe, [string[]]$arguments) {
        $p = Start-Process -FilePath $exe -ArgumentList $arguments -Wait -PassThru -WindowStyle Hidden
        return $p.ExitCode
    }

    # The list uninstall.ps1 goes by: one JSON line for each thing MADE here (tools\installer\manifest.py writes the same file)
    $Manifest = if ($env:MICE_MANIFEST) { $env:MICE_MANIFEST } else { Join-Path $env:LOCALAPPDATA 'MICE\install_manifest.jsonl' }
    function Note-Made([hashtable]$what) {
        try {
            New-Item -ItemType Directory -Force -Path (Split-Path $Manifest -Parent) | Out-Null
            $row = @{ root = $Root } + $what
            [IO.File]::AppendAllText($Manifest, (ConvertTo-Json $row -Compress) + "`n", (New-Object Text.UTF8Encoding $false))
        } catch { }
    }
    function Get-Programs {
        $h = @{}
        foreach ($top in 'HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',
                         'HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall') {
            $reg = $top -replace '^HKCU', 'HKEY_CURRENT_USER' -replace '^HKLM', 'HKEY_LOCAL_MACHINE'
            foreach ($k in @(Get-ChildItem "Registry::$reg" -ErrorAction SilentlyContinue)) {
                $name = $k.GetValue('DisplayName')
                if ($name -and -not $k.GetValue('SystemComponent')) { $h["$top\$($k.PSChildName)"] = "$name" }
            }
        }
        return $h
    }
    function Note-Programs([hashtable]$before, [string]$names) {
        $now = Get-Programs
        foreach ($k in $now.Keys) {
            if (-not $before.ContainsKey($k) -and $now[$k] -match $names) { Note-Made @{ kind = 'program'; key = $k; name = $now[$k] } }
        }
    }

    try {
    Write-Host ''
    # Elevate ONCE upfront if system tools (Git or VC++ Runtime) are missing, so the user clicks Yes only once.
    $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    $needVc  = -not ((Test-Path "$env:SystemRoot\System32\msvcp140.dll") -and (Test-Path "$env:SystemRoot\System32\vcruntime140_1.dll"))
    $needGit = -not (Get-Command git -ErrorAction SilentlyContinue) -and -not (Test-Path "$env:ProgramFiles\Git\cmd\git.exe") -and -not (Test-Path "$Root\.tools\git\cmd\git.exe")
    # the firewall rule that lets phones and other PCs open MICE rides on the same Yes press (user 2026-12-19)
    $needFw  = -not (Get-NetFirewallRule -Name 'MICE-LAN' -ErrorAction SilentlyContinue)
    if (-not $isAdmin -and -not $env:MICE_NO_ELEVATE -and ($needVc -or $needGit -or $needFw)) {
        Write-Host ([regex]::Unescape('  \u0e01\u0e33\u0e25\u0e31\u0e07\u0e02\u0e2d\u0e2a\u0e34\u0e17\u0e18\u0e34\u0e4c\u0e1c\u0e39\u0e49\u0e14\u0e39\u0e41\u0e25\u0e04\u0e23\u0e31\u0e49\u0e07\u0e40\u0e14\u0e35\u0e22\u0e27 (\u0e01\u0e14 Yes \u0e23\u0e2d\u0e1a\u0e40\u0e14\u0e35\u0e22\u0e27 \u0e2b\u0e25\u0e31\u0e07\u0e08\u0e32\u0e01\u0e19\u0e31\u0e49\u0e19\u0e08\u0e30\u0e15\u0e34\u0e14\u0e15\u0e31\u0e49\u0e07\u0e43\u0e2b\u0e49\u0e08\u0e19\u0e08\u0e1a)...'))
        Write-Host '  Asking for administrator permission ONCE (press Yes once; everything else installs automatically)...'
        $setEnv = "`$env:MICE_NO_ELEVATE='1'; `$env:MICE_ROOT='$($Root -replace "'","''")'; `$env:MICE_BRANCH='$($Branch -replace "'","''")';"
        foreach ($n in 'MICE_PROFILE', 'MICE_ARGS', 'MICE_LANG', 'MICE_OPTIONAL', 'MICE_MANIFEST') {
            $v = [Environment]::GetEnvironmentVariable($n)
            if ($v) { $setEnv += " `$env:$n='$($v -replace "'","''")';" }
        }
        $runCmd = if ($PSCommandPath -and (Test-Path $PSCommandPath)) { "& '$($PSCommandPath -replace "'","''")'" } else { "irm https://raw.githubusercontent.com/$Repo/$Branch/install.ps1 | iex" }
        try {
            # no -Wait: it also waits for the hub the install starts, so this window would never come back (test PC, 2026-12-03)
            Start-Process -FilePath 'powershell.exe' -Verb RunAs -ErrorAction Stop -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-NoExit', '-Command', "$setEnv $runCmd")
            return
        } catch {
            Write-Host '  (continuing without administrator permission)'
        }
    }
    Say 'intro'
    Keep-Awake $true
    if (-not [Environment]::Is64BitOperatingSystem) { throw 'This installer needs 64-bit Windows 10 or 11.' }

    # 1. internet + warm up Windows Root CA store via Schannel (a brand-new Windows 11 PC lazy-loads
    #    Root CAs on first Schannel request; Python's OpenSSL cannot trigger that download itself)
    $online = $false
    foreach ($u in 'https://github.com', 'https://www.python.org', 'https://pypi.org', 'https://ollama.com', 'https://huggingface.co', 'https://nodejs.org') {
        try { Invoke-WebRequest -Uri $u -UseBasicParsing -Method Head -TimeoutSec 10 | Out-Null; $online = $true } catch { }
    }
    if (-not $online) { Say 'net'; return }

    if (-not (Test-Path $Root)) {
        New-Item -ItemType Directory -Force -Path $Root | Out-Null
        Note-Made @{ kind = 'folder'; path = $Root }
    }
    if (-not ((Test-Cased $Root) -and (Test-Cased $Ours))) {
        Set-Location $env:TEMP
        Stop-Mice $Root $Ours
        Rename-Cased $Ours
        Rename-Cased $Root
    }

    # 2. Git (optional: without it the program comes as a zip)
    function Find-Git {
        $g = Get-Command git -ErrorAction SilentlyContinue
        if ($g) { return $g.Source }
        foreach ($p in "$env:ProgramFiles\Git\cmd\git.exe", "${env:ProgramFiles(x86)}\Git\cmd\git.exe",
                       "$env:LOCALAPPDATA\Programs\Git\cmd\git.exe", "$Root\.tools\git\cmd\git.exe") {
            if (Test-Path $p) { return $p }
        }
        return $null
    }
    $git = Find-Git
    if (-not $git) {
        Say 'tools' 'Git'
        $had = Get-Programs
        if (Get-Command winget -ErrorAction SilentlyContinue) {
            try { Run-Quiet 'winget' @('install', '--id', 'Git.Git', '-e', '--silent', '--accept-package-agreements', '--accept-source-agreements') | Out-Null } catch { }
            Refresh-Path; $git = Find-Git
        }
        Note-Programs $had '^Git\b'
    }
    if (-not $git) {                                     # MinGit: a zip, no installer, no admin rights
        try {
            $rel = Invoke-RestMethod -Uri 'https://api.github.com/repos/git-for-windows/git/releases/latest' -Headers @{ 'User-Agent' = 'mice-installer' }
            $asset = $rel.assets | Where-Object { $_.name -match '^MinGit-[\d.]+-64-bit\.zip$' } | Select-Object -First 1
            if ($asset) {
                $zip = Join-Path $env:TEMP $asset.name
                Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zip -UseBasicParsing
                if (-not (Test-Path "$Root\.tools")) { Note-Made @{ kind = 'folder'; path = "$Root\.tools" } }
                Expand-Archive -Path $zip -DestinationPath "$Root\.tools\git" -Force
                Remove-Item -Force $zip -ErrorAction SilentlyContinue
                $git = Find-Git
            }
        } catch { }
    }
    if (-not $git) { Say 'nogit' }

    # 3. Python 3.13 preferred (Face_Regonize setup requires py -3.13; 3.10-3.12 fallback if 3.13 install fails)
    function Find-Python([bool]$only313 = $false) {
        $cands = @()
        $vers = if ($only313) { @('3.13') } else { @('3.13', '3.12', '3.11', '3.10') }
        $dirs = if ($only313) { @('313') } else { @('313', '312', '311', '310') }
        $pat  = if ($only313) { '^313$' } else { '^3(10|11|12|13)$' }
        $pyCmd = Get-Command py -ErrorAction SilentlyContinue
        $pyExe = if ($pyCmd) { $pyCmd.Source } else { $null }
        if (-not $pyExe) {
            foreach ($lp in "$env:LOCALAPPDATA\Programs\Python\Launcher\py.exe", "$env:SystemRoot\py.exe") {
                if (Test-Path $lp) { $pyExe = $lp; break }
            }
        }
        foreach ($v in $vers) {
            if ($pyExe) { try { $e = (& $pyExe "-$v" -c 'import sys;print(sys.executable)' 2>$null); if ($e) { $cands += $e } } catch { } }
        }
        foreach ($v in $dirs) {
            $cands += "$env:LOCALAPPDATA\Programs\Python\Python$v\python.exe", "$env:ProgramFiles\Python$v\python.exe"
        }
        $c = Get-Command python -ErrorAction SilentlyContinue
        if ($c) { $cands += $c.Source }
        foreach ($p in $cands) {
            if (-not $p -or $p -match 'WindowsApps' -or -not (Test-Path $p)) { continue }   # skip the Microsoft Store stub
            try {
                # no double quotes inside the code: Windows PowerShell 5.1 strips them when it calls a program
                $ver = (& $p -c 'import sys;print(sys.version_info[0]*100+sys.version_info[1])' 2>$null)
                if ($ver -match $pat) { return $p }
            } catch { }
        }
        return $null
    }
    $python = Find-Python $true
    if (-not $python) {
        Say 'tools' 'Python 3.13'
        $had = Get-Programs
        if (Get-Command winget -ErrorAction SilentlyContinue) {
            try { Run-Quiet 'winget' @('install', '--id', 'Python.Python.3.13', '-e', '--silent', '--accept-package-agreements', '--accept-source-agreements') | Out-Null } catch { }
            Refresh-Path; $python = Find-Python $true
        }
        if (-not $python) {
            $exe = Join-Path $env:TEMP 'python-installer.exe'
            Invoke-WebRequest -Uri $PyUrl -OutFile $exe -UseBasicParsing
            Run-Quiet $exe @('/quiet', 'InstallAllUsers=0', 'PrependPath=0', 'Include_launcher=1', 'Include_test=0', 'Shortcuts=0') | Out-Null
            Remove-Item -Force $exe -ErrorAction SilentlyContinue
            Refresh-Path; $python = Find-Python $true
        }
        Note-Programs $had '^Python\b'
    }
    if (-not $python) { $python = Find-Python $false }
    if (-not $python) { Say 'nopy'; return }

    # 3b. Visual C++ Redistributable x64 (ctranslate2/faster-whisper and onnxruntime need msvcp140.dll + vcruntime140_1.dll on a fresh PC)
    if (-not ((Test-Path "$env:SystemRoot\System32\msvcp140.dll") -and (Test-Path "$env:SystemRoot\System32\vcruntime140_1.dll"))) {
        Say 'tools' 'Visual C++ Runtime'
        $had = Get-Programs
        $vcOk = $false
        if (Get-Command winget -ErrorAction SilentlyContinue) {
            try { Run-Quiet 'winget' @('install', '--id', 'Microsoft.VCRedist.2015+.x64', '-e', '--silent', '--accept-package-agreements', '--accept-source-agreements') | Out-Null } catch { }
            $vcOk = (Test-Path "$env:SystemRoot\System32\msvcp140.dll") -and (Test-Path "$env:SystemRoot\System32\vcruntime140_1.dll")
        }
        if (-not $vcOk) {
            try {
                $vcExe = Join-Path $env:TEMP 'vc_redist.x64.exe'
                Invoke-WebRequest -Uri 'https://aka.ms/vs/17/release/vc_redist.x64.exe' -OutFile $vcExe -UseBasicParsing
                Run-Quiet $vcExe @('/install', '/quiet', '/norestart') | Out-Null
                Remove-Item -Force $vcExe -ErrorAction SilentlyContinue
            } catch { }
        }
        Note-Programs $had 'Visual C\+\+'
    }

    # 4. the program itself (PowerShell 5.1 turns native stderr like git's "Cloning into..." into a crash under Stop)
    Say 'code'
    $newCode = -not (Test-Path $Ours)
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    if (Test-Path "$Ours\.git") {
        if ($git) {
            & $git -C $Ours pull --ff-only | Out-Host
            if ($LASTEXITCODE -ne 0) { Write-Host '  (could not update; using the copy that is here)' }
        }
    } elseif ($git) {
        & $git clone --depth 1 --branch $Branch "https://github.com/$Repo.git" $Ours | Out-Host
        if ($LASTEXITCODE -ne 0) { $ErrorActionPreference = $prevEap; throw 'git clone failed' }
    } else {
        $ErrorActionPreference = $prevEap
        if (Test-Path "$Ours\tools\install_MICE.py") {
            Write-Host '  (using the copy that is here)'
        } else {
            $zip = Join-Path $env:TEMP 'mice.zip'
            $tmp = Join-Path $env:TEMP 'mice_unzip'
            if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
            Invoke-WebRequest -Uri "https://github.com/$Repo/archive/refs/heads/$Branch.zip" -OutFile $zip -UseBasicParsing
            Expand-Archive -Path $zip -DestinationPath $tmp -Force
            Move-Item -Path (Get-ChildItem $tmp | Select-Object -First 1).FullName -Destination $Ours
            Remove-Item -Recurse -Force $zip, $tmp -ErrorAction SilentlyContinue
        }
    }
    $ErrorActionPreference = $prevEap
    if ($newCode -and (Test-Path $Ours)) { Note-Made @{ kind = 'folder'; path = $Ours } }
    if (-not (Test-Path "$Ours\tools\install_MICE.py")) { throw 'the program files are missing' }

    # 5. hand over
    Say 'go'
    $extra = @()
    if ($env:MICE_ARGS) { $extra = @($env:MICE_ARGS -split '\s+' | Where-Object { $_ }) }
    if ($git) { $env:Path = "$(Split-Path $git -Parent);$env:Path" }
    $pyLauncherDir = "$env:LOCALAPPDATA\Programs\Python\Launcher"
    if (Test-Path "$pyLauncherDir\py.exe") { $env:Path = "$pyLauncherDir;$env:Path" }
    $ErrorActionPreference = 'Continue'
    & $python "$Ours\tools\install_MICE.py" --root $Root @extra
    $pyCode = $LASTEXITCODE
    $ErrorActionPreference = $prevEap
    if ($pyCode -ne 0) { Say 'fail' }
    } catch {
        Write-Host ('  ' + $_.Exception.Message)
        Say 'fail'
    } finally { Keep-Awake $false }
}
