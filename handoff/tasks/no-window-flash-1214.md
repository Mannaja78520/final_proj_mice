# Hide Windows console flash in tools and qc subprocess calls

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Conversation:
Lease-until:
Status: done
Waiting-for:
Updated: 2026-12-14 13:58 +0700
Branch: gemini/no-window-flash-1214
Last commit: 749a411b
Plan: -

## Goal
Audit `tools/` and `qc/` for `subprocess.run` / `subprocess.Popen` / `call` / `check_output` / `check_call` calls on Windows that lack `CREATE_NO_WINDOW`, and add `creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)` where safe without breaking interactive CLI tools.

## Requirements and decisions
- 2026-12-14 (parent agent): Reuse repo's `getattr(subprocess, "CREATE_NO_WINDOW", 0)` pattern; skip interactive CLI tools that need a console.

## Doing now
Re-verifying `check_build_split`, `check_changelog`, and `check_handoff_first` before committing and opening PR.

## File status
Baseline: 749a411b

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `tools/**/*.py` (57 files) | Add `CREATE_NO_WINDOW` to non-interactive subprocess calls | modified | `--changed` QC | uncommitted |
| `qc/**/*.py` (89 files) | Add `CREATE_NO_WINDOW` to non-interactive subprocess calls | modified | `--changed` QC | uncommitted |
| `docs/changelog/entries/2026-12-14-no-window-flash-1214.md` | Added changelog entry | added | `check_changelog` | uncommitted |
| `docs/CHANGELOG.md` | Rebuilt changelog | modified | `check_changelog` | uncommitted |
| `handoff/tasks/no-window-flash-1214.md` | Task record | added | `check_handoff_first` | uncommitted |

## Facts found
- `qc/checks/check_no_console_window.py` checks `main_python/` and `apps/` only; `tools/` and `qc/` use inline `creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)`.
- Interactive foreground calls intentionally left without `CREATE_NO_WINDOW`: `tools/ai_panel.py:505`, `tools/lab_menu.py:199`, `tools/ollama_serve.py:129`, `tools/split_template/run_alone.py:60`, `tools/tidy_pc.py:388`, `qc/run.py:8`.

## Done
- Patched 309 non-interactive `subprocess` calls in 144 `tools/` and `qc/` files plus `kw.setdefault` in `tools/land.py` and `tools/make_app_branch.py`.
- Added changelog entry and rebuilt `docs/CHANGELOG.md`.

## Next
1. Commit, push `gemini/no-window-flash-1214`, open PR with `auto-merge` label, and remove `.staging/no-window-flash-1214`.

## Blocked
- nothing
