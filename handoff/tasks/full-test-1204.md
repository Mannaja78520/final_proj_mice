# One-command full test + CPU/GPU split detection

Owner: claude:full-test-1204
Conversation: cmsg_01R7BbYxaTb3Yv9YS3gQaaA34vrw2KHR9DFsubahjAdU8v
Lease-until: 2026-12-04 05:31 +0000
Status: doing
Updated: 2026-12-04 04:46 +0000
Branch: claude/project-thread-l1jlxo
Last commit: <sha>
Plan: <plan ids, e.g. A45-11>

## Goal
(1) One command to run the full test (QC + docs/experiments/2026-12-03_nuc/run_all.py, every app, every chip), with the secret face-test zip passed as a path or picked in a window. (2) Installer: CPU vendor and GPU vendor are separate; detect each (Intel/AMD CPU with iGPU/NPU; NVIDIA/AMD/none dGPU), right runtime per combination, old profile names keep working. AMD is untested on real hardware.

## Doing now
Step 1: split detection in main_python/resource_hardware.py (split_hardware) + config/gpu_vendors.json (cpus, kindOrder) + config/install_profiles.json (amd-apu profile, layers) + tools/installer (steps.py, profiles.py, system.py, context.py) + install_text.json. Then step 2: tools/full_test.py + test.ps1 + config/full_test.json.

## File status
Baseline: <starting SHA; reconcile owned commits, working diff and untracked files>

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `<repo/relative/path>` | <short change> | pending | not run | uncommitted |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- <file:line - what it does / why it matters; so the next AI does not read it again>

## Done
- <what landed, with PR or commit and how it was verified>

## Next
1. <the next concrete step, with the command if there is one>

## Blocked
- <what it waits on: robot, user account, a person, a decision; or "nothing">
