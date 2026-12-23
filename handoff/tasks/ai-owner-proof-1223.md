# Take over a task only when its AI is proven stopped

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: project
Conversation: ai-audit-fix-1223
Lease-until: 2026-12-23 13:44 +0700
Status: doing
Waiting-for:
Updated: 2026-12-23 12:59 +0700
Branch: claude/ai-owner-proof-1223
Last commit: ac73015c
Plan: -

## Goal
Fix the ten findings of the AI teamwork audit. This task: items 1 to 3 (takeover with proof, one gate for direct dispatch, honest availability).

## Requirements and decisions
- 2026-12-23, user (project thread): fix all ten audit items to the end, shared rules and config included.
- Item 1: a task moves to another worker only when the former process is proven gone; unclear stays with the owner.
- Item 2: direct Codex and Gemini dispatch obeys pause, lease and tier like AI Watch.
- Item 3: a ping timeout is "unknown", not "unavailable"; use the real quota when it can be read.
- Kind: rules tasks are never taken over by themselves (rule of 2026-12-21).

## Doing now
Items 2 and 3: gate in codex_dispatch.py / gemini_dispatch.py, then pinger status.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 066cf058

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | - | modified | not run | uncommitted |
| `docs/CHANGELOG.md` | - | modified | not run | uncommitted |
| `docs/changelog/entries/2026-12-23-ai-owner-proof-1223.md` | - | added | not run | uncommitted |
| `docs/systems.json` | - | modified | not run | uncommitted |
| `docs/systems/agents.md` | - | modified | not run | uncommitted |
| `docs/systems/ai-watch.md` | - | modified | not run | uncommitted |
| `docs/systems/motion-smooth.md` | - | modified | not run | uncommitted |
| `docs/systems/qc.md` | - | modified | not run | uncommitted |
| `qc/checks/check_direct_gate.py` | - | added | not run | uncommitted |
| `qc/checks/check_owner_proof.py` | - | added | not run | uncommitted |
| `tools/codex_dispatch.py` | - | modified | not run | uncommitted |
| `tools/gemini_dispatch.py` | - | modified | not run | uncommitted |
| `tools/handoff.py` | - | modified | not run | uncommitted |
| `tools/handoff_live.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/completion.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/direct_gate.py` | - | added | not run | uncommitted |
| `tools/limitwatch/lease_dispatch.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/owner_proof.py` | - | added | not run | uncommitted |
| `tools/limitwatch/pinger.py` | - | modified | not run | uncommitted |
| `tools/limitwatch/watcher.py` | - | modified | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- `tools/limitwatch/owner_proof.py`: record in `.local/ai_watch/owners/<task>.json`; anything unclear means "not proven".
- `tools/limitwatch/direct_gate.py`: gate for `codex_dispatch.py` / `gemini_dispatch.py`; AI Watch launches pass through `MICE_DISPATCH_TASK`.
- `tools/limitwatch/pinger.py` `_unclear`: a ping without answer reads the quota, else status `unknown`.
- run_qc holds one lock per PC: give all check names to one command, parallel commands only wait.

## Done
- Code and new checks for items 1 to 3 written; `check_owner_proof` and `check_direct_gate` pass.

## Next
1. Related checks, `--changed`, independent review, PR with auto-merge, follow to merge.

## Blocked
- nothing
