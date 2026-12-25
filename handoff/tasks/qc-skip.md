# Do not rerun a QC selection that already passed on identical files

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-26 01:12 +0700
Branch: claude/qc-skip
Last commit: 57307f98
Plan: -

## Goal
Stop spending time on a QC rerun when nothing changed (user, 2026-12-25, project chat), without ever passing untested work.

## Requirements and decisions
- 2026-12-26, coordinator relay: the user was told QC will skip a rerun when nothing changed; include it after the tool-limit trial.

## Doing now
New `qc/lib/passcache.py`, used by `qc/run_qc.py`. `docs/systems.json` already owns `qc/`; regenerate `docs/systems/qc.md`.
- Key: sha256 of HEAD, origin/main, and every file from `git ls-files -z -co --exclude-standard` (CRLF read as LF, because the web build rewrites line ends). Left out: the volatile names `tree_fingerprint` already skips (moved to one shared set: `promt.md`, `PLAN.html`, `plan_state.js`, `BRIDGE.md`, `settings_shared.json`, the timing files, the receipt and so on).
- Store `.local/qc_pass.json`: the key, and per check name its own pass time and pass count. A green run writes only if the key is the same at start and end. A new key replaces the stored one. A red run writes nothing.
- The decision is inside `main()` AFTER the web build and check selection, so a skip still builds (and fails if the build fails). A skip still waits for the run lock. Skip only when every wanted check has a pass under 6 hours old for this key.
- Output of a skip keeps the line `tools/land.py` parses: `QC PASS  N passed, 0 failed in X.Xs (not run again: same files passed at HH:MM; --again to force)`.
- Never skip: full suite (writes the receipt), `--again`, `--rebuild-firmware`, `--shard`, `--windows-only`, `--pc-only`, `-v`, CI, `MICE_QC_ONLY`, no git.
- `tools/sabotage.py` passes `--again`.
Check: new `qc/checks/check_qc_passcache.py` on a throwaway git repo: same files skip, CRLF-only change skips; edit, commit, new untracked file with a Thai name, origin/main moving, expiry, unknown check name do not skip; key change mid-run stores nothing; a red run keeps the stored passes. `--again` covered by the eligibility function. Then a real double run.
Undo: delete the two new files and the few lines in `run_qc.py` and `sabotage.py`.

## Plan review
- Round 1, gemini: CHANGES
  - `tools/land.py:79,105` runs `run_qc.py --quick` (not in Never skip) and matches `QC PASS\s+(\d+) passed, (\d+) failed in ([\d.]+)s`; keep that format on one `QC PASS` line (so `--quiet`'s `QUIET_SHOW` also keeps the time/`--again` hint) or skipped `--quick` breaks `land.py`.
  - Volatile exclusions miss `docs/PLAN.html` and `docs/plan_state.js` (and `settings_shared.json`/`BRIDGE.md`, see `tree_fingerprint()`): `run_qc.py`'s `_plan()` rewrites them in non-`.staging` checkouts, making start!=end key so cache never saves; 3 of the 4 listed files are already in `.gitignore`.
  - Lock/build ordering: checking cache inside `main()` still waits on `RunLock` and runs `build_web.py` on skips; checking before them must separate `--no-build` passes from built passes, otherwise a `--no-build` cache hit skips `build_web.py` and prints `QC PASS` on broken web templates/JS.
  - Storing one `time` with a check list either overwrites prior checks passed on the same key or silently extends their 6 h expiry on merge; store `{stem: timestamp}` per check for the current key instead.
  - Missed files/callers: `docs/systems.json` already owns `qc/`, so the needed update is regenerating `docs/systems/qc.md` (`check_systems`); `tools/sabotage.py:55,115` reruns identical restored bytes and will skip its post-restore verification unless it passes `--again` (or nested `MICE_QC_LOCK_OWNER` runs never skip).
  - Key/tests: use `git ls-files -z` (or `-c core.quotepath=off`) so Thai/non-ASCII filenames are not quoted; add tests for mid-run edit refusing cache write, red run keeping another key's cache, `--again`, and `origin/main` moving.
- Round 2, gemini: CHANGES
  - Non-git staging copies break the key: `promote.py:112` omits `.git` and `.gitignore:47` ignores `.staging*/`, so running git inside `.staging/main` without checking `(CODE / ".git").exists()` (as `qc/lib/scope.py:80` does) climbs to the parent repo, gets empty `git ls-files -z -co --exclude-standard`, and skips QC after edits.
  - Deleted tracked files: `git ls-files -c` still emits index paths removed from disk, so reading bytes crashes with `FileNotFoundError` unless missing files are caught and hashed with a distinct deleted marker.
  - Staged vs untracked blur: `git ls-files -co` merges cached (`-c`) and untracked (`-o`), so unstaging a new `docs/changelog/entries/` file keeps the exact same key while `qc/checks/check_changelog.py:40` (`git diff --name-only base`) flips from PASS to FAIL; hash `-c` and `-o` separately.
  - Empty `wanted` and `broken` checks: `qc/run_qc.py:536-548` yields `wanted=[]` for `--quick <slow-check>` and puts import errors in `broken` (`run_qc.py:822`); skip only when `wanted and not broken`, and unlink `nopop_guard`'s `opened_log` (`run_qc.py:465,820`) before returning.
  - Never-skip gaps: `qc/run_qc.py:459` accepts `--verbose` alongside `-v`, and `qc/lib/fw_cache.py:55` reads `MICE_QC_REBUILD` directly (not only `--rebuild-firmware`); include both in never-skip.
  - Missing tests in `check_qc_passcache.py`: cover a non-git subdir inside an ignoring parent repo, an unstaged deletion of a tracked file, unstaging a new file, and empty `wanted` / `broken` check refusal.
Plan decision: claude - took every round 2 fix: skip needs `.git` in the checkout itself (else no skip); a deleted tracked file hashes as a marker; tracked and untracked lists are hashed apart; skip needs a non-empty selection with no broken check (and the no-popup log is still removed); `--verbose` and `MICE_QC_REBUILD` never skip; the listed tests are added.
