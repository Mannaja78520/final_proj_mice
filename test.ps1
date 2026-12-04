# MICE one-command FULL TEST (bootstrap). ASCII only on purpose: Thai text is written as \uXXXX escapes so it survives
# `irm | iex` and any file encoding.
#
#   irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/test.ps1 | iex
#
# What it does: makes sure MICE is installed (runs install.ps1 first when it is not), updates the program, then runs
# tools\full_test.py: quality checks, every app on every chip, the secret face pack (when you give its zip), a few event
# videos. It writes a plain summary and a report with charts. Nothing is sent anywhere. See docs/FULL_TEST.md.
# Options are environment variables set BEFORE the command (iex cannot take parameters):
#   $env:MICE_FACETEST_ZIP = 'D:\mice_nuc_all.zip'   the secret face pack; without it a window asks (person present) or the face tests are skipped
#   $env:MICE_ROOT = 'D:\MICE'         install folder (default C:\MICE)
#   $env:MICE_BRANCH = 'main'          which version of the program
#   $env:MICE_TEST_ARGS = '--qc none --no-videos'   extra options for tools\full_test.py (see its help)
& {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch { }
    try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }
    $env:PYTHONUTF8 = '1'

    $Repo   = 'Mannaja78520/final_proj_mice'
    $Branch = if ($env:MICE_BRANCH) { $env:MICE_BRANCH } else { 'main' }
    $Root   = if ($env:MICE_ROOT) { $env:MICE_ROOT } else { 'C:\MICE' }
    $Ours   = Join-Path $Root 'MICE_system'
    $Py     = Join-Path $Ours '.local\venv\Scripts\python.exe'

    $M = @{
        intro = @{ th = [regex]::Unescape('\u0e01\u0e33\u0e25\u0e31\u0e07\u0e40\u0e15\u0e23\u0e35\u0e22\u0e21\u0e17\u0e14\u0e2a\u0e2d\u0e1a MICE \u0e40\u0e15\u0e47\u0e21\u0e23\u0e30\u0e1a\u0e1a\u0e1a\u0e19\u0e40\u0e04\u0e23\u0e37\u0e48\u0e2d\u0e07\u0e19\u0e35\u0e49 (\u0e43\u0e0a\u0e49\u0e40\u0e27\u0e25\u0e32\u0e19\u0e32\u0e19 \u0e1b\u0e25\u0e48\u0e2d\u0e22\u0e40\u0e04\u0e23\u0e37\u0e48\u0e2d\u0e07\u0e44\u0e27\u0e49\u0e40\u0e09\u0e22 \u0e46 \u0e2d\u0e22\u0e48\u0e32\u0e40\u0e1b\u0e34\u0e14\u0e42\u0e1b\u0e23\u0e41\u0e01\u0e23\u0e21\u0e2b\u0e19\u0e31\u0e01\u0e2d\u0e37\u0e48\u0e19)...'); en = 'Getting ready for the full MICE test on this PC (it takes a long time: leave the PC alone and do not open other heavy programs)...' }
        noinstall = @{ th = [regex]::Unescape('\u0e22\u0e31\u0e07\u0e44\u0e21\u0e48\u0e44\u0e14\u0e49\u0e15\u0e34\u0e14\u0e15\u0e31\u0e49\u0e07 MICE \u0e1a\u0e19\u0e40\u0e04\u0e23\u0e37\u0e48\u0e2d\u0e07\u0e19\u0e35\u0e49: \u0e08\u0e30\u0e15\u0e34\u0e14\u0e15\u0e31\u0e49\u0e07\u0e43\u0e2b\u0e49\u0e01\u0e48\u0e2d\u0e19 \u0e41\u0e25\u0e49\u0e27\u0e17\u0e14\u0e2a\u0e2d\u0e1a\u0e15\u0e48\u0e2d\u0e40\u0e2d\u0e07'); en = 'MICE is not installed on this PC yet: installing it first, then the test continues by itself' }
        noverify = @{ th = [regex]::Unescape('\u0e15\u0e34\u0e14\u0e15\u0e31\u0e49\u0e07\u0e44\u0e21\u0e48\u0e2a\u0e33\u0e40\u0e23\u0e47\u0e08 \u0e25\u0e2d\u0e07\u0e23\u0e31\u0e19\u0e04\u0e33\u0e2a\u0e31\u0e48\u0e07\u0e40\u0e14\u0e34\u0e21\u0e2d\u0e35\u0e01\u0e04\u0e23\u0e31\u0e49\u0e07 \u0e21\u0e31\u0e19\u0e08\u0e30\u0e17\u0e33\u0e15\u0e48\u0e2d\u0e08\u0e32\u0e01\u0e17\u0e35\u0e48\u0e04\u0e49\u0e32\u0e07'); en = 'The install did not finish: run the same command again, it continues where it stopped' }
        nozip = @{ th = [regex]::Unescape('\u0e44\u0e21\u0e48\u0e44\u0e14\u0e49\u0e23\u0e30\u0e1a\u0e38\u0e44\u0e1f\u0e25\u0e4c zip \u0e43\u0e1a\u0e2b\u0e19\u0e49\u0e32\u0e17\u0e14\u0e2a\u0e2d\u0e1a: \u0e16\u0e49\u0e32\u0e21\u0e35\u0e04\u0e19\u0e2d\u0e22\u0e39\u0e48\u0e2b\u0e19\u0e49\u0e32\u0e08\u0e2d\u0e08\u0e30\u0e21\u0e35\u0e2b\u0e19\u0e49\u0e32\u0e15\u0e48\u0e32\u0e07\u0e43\u0e2b\u0e49\u0e40\u0e25\u0e37\u0e2d\u0e01 \u0e16\u0e49\u0e32\u0e44\u0e21\u0e48\u0e21\u0e35\u0e08\u0e30\u0e02\u0e49\u0e32\u0e21\u0e01\u0e32\u0e23\u0e17\u0e14\u0e2a\u0e2d\u0e1a\u0e43\u0e1a\u0e2b\u0e19\u0e49\u0e32\u0e08\u0e23\u0e34\u0e07\u0e41\u0e25\u0e30\u0e1a\u0e2d\u0e01\u0e44\u0e27\u0e49\u0e43\u0e19\u0e1c\u0e25\u0e2a\u0e23\u0e38\u0e1b'); en = 'No face test zip was given: with a person at the screen a window lets you choose it, otherwise the real-picture face tests are skipped and the summary says so' }
        go = @{ th = [regex]::Unescape('\u0e40\u0e23\u0e34\u0e48\u0e21\u0e17\u0e14\u0e2a\u0e2d\u0e1a...'); en = 'Starting the test...' }
        done = @{ th = [regex]::Unescape('\u0e17\u0e14\u0e2a\u0e2d\u0e1a\u0e08\u0e1a\u0e41\u0e25\u0e49\u0e27 \u0e14\u0e39\u0e1c\u0e25\u0e2a\u0e23\u0e38\u0e1b\u0e43\u0e19\u0e42\u0e1f\u0e25\u0e40\u0e14\u0e2d\u0e23\u0e4c\u0e17\u0e35\u0e48\u0e41\u0e2a\u0e14\u0e07\u0e14\u0e49\u0e32\u0e19\u0e1a\u0e19 (\u0e44\u0e1f\u0e25\u0e4c SUMMARY.md)'); en = 'The test is finished: read SUMMARY.md in the folder shown above' }
    }
    function Say([string]$key) {
        foreach ($l in 'th', 'en') { Write-Host ('  ' + $M[$key][$l]) }
    }

    try {
        Write-Host ''
        Say 'intro'
        # 1. MICE must be installed (the installer is safe to run again and does nothing for what is done)
        if (-not (Test-Path $Py)) {
            Say 'noinstall'
            $env:MICE_ROOT = $Root
            $env:MICE_BRANCH = $Branch
            Invoke-RestMethod -Uri "https://raw.githubusercontent.com/$Repo/$Branch/install.ps1" | Invoke-Expression
        }
        if (-not (Test-Path $Py)) { Say 'noverify'; return }
        # 2. the newest test tools (a copy that cannot be updated is used as it is)
        $git = Get-Command git -ErrorAction SilentlyContinue
        if ($git -and (Test-Path "$Ours\.git")) {
            $prev = $ErrorActionPreference
            $ErrorActionPreference = 'Continue'
            & $git.Source -C $Ours pull --ff-only 2>&1 | Out-Host
            $ErrorActionPreference = $prev
        }
        if (-not $env:MICE_FACETEST_ZIP) { Say 'nozip' }
        # 3. hand over
        Say 'go'
        $extra = @()
        if ($env:MICE_TEST_ARGS) { $extra = $env:MICE_TEST_ARGS -split '\s+' | Where-Object { $_ } }
        $ErrorActionPreference = 'Continue'
        & $Py "$Ours\tools\full_test.py" @extra
        Say 'done'
    } catch {
        Write-Host ('  ' + $_.Exception.Message)
    }
}
