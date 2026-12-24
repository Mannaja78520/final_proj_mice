# Lab 2026-12-24: fix the show-crash and finish the Nong tests

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 13:26 +0700
Branch: claude/lab-nong-1224
Last commit: 0925eb0b
Plan: -

## Goal
User 2026-12-24 (lab, project chat): test everything on the real Nong (id 67) and fix what breaks. First: the 2026-12-23 show crash.

## Requirements and decisions
- Record each agreed requirement or decision, its date and source (chat/thread or document), and supersession when applicable. Keep unresolved questions separate. Do not put private data in this public repo.

## Doing now
Fix the reboot on an unreadable sequence step: firmware/src/core/YamlSafe.h, SDStore.cpp, SequencePlayer.cpp. Checked by check_seq_steps, check_qemu_firmware (boots the image, plays a broken step), then OTA and the same broken file on the real robot. Then the remaining robot tests; raw numbers go to docs/experiments/experiment-records.md.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: bae858f0

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | 0925eb0b |
| `docs/changelog/entries/2026-12-24-seq-bad-step.md` | - | added | not run | 0925eb0b |
| `docs/systems/fw-core.md` | - | modified | not run | 0925eb0b |
| `firmware/src/core/SDStore.cpp` | - | modified | not run | 0925eb0b |
| `firmware/src/core/SequencePlayer.cpp` | - | modified | not run | 0925eb0b |
| `firmware/src/core/YamlSafe.h` | - | added | not run | 0925eb0b |
| `qc/checks/check_qemu_firmware.py` | - | modified | not run | uncommitted |
| `qc/checks/check_seq_steps.py` | - | modified | not run | 0925eb0b |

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

## Plan review
- Round 1, gemini: CHANGES
  - 1. Wrong root-cause assumption: [experiment-records.md](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/docs/experiments/experiment-records.md#L4208-L4218) shows `show_en_s.yaml` crashed 1 of 2 runs with no backtrace (`cause is unknown`), so a static broken YAML step cannot explain it; read `CRASH?` on nong 67 before rebuilding/OTA overwrites the matching ELF or core dump, and remove the unverified 2026-12-23 claim from [YamlSafe.h](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/core/YamlSafe.h#L2-L4) and [2026-12-24-seq-bad-step.md](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/docs/changelog/entries/2026-12-24-seq-bad-step.md#L8).
  - 2. Uncaught NULL-deref crash remains in [YamlSafe.h](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/core/YamlSafe.h#L10-L20): on empty, whitespace, or comment-only YAML, libyaml returns `1` with `root == NULL` ([loader.c](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/.pio/libdeps/mice_nong/YAMLDuino/src/libyaml/loader.c#L102-L105), [api.c](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/.pio/libdeps/mice_nong/YAMLDuino/src/libyaml/api.c#L1192-L1201)), and YAMLDuino dereferences `yamlNode->type` without throwing ([ArduinoYaml.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/.pio/libdeps/mice_nong/YAMLDuino/src/ArduinoYaml.cpp#L1044), [ArduinoYaml.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/.pio/libdeps/mice_nong/YAMLDuino/src/ArduinoYaml.cpp#L1268-L1284)), causing a CPU panic `try/catch` cannot catch.
  - 3. That NULL deref is reachable on three live paths: a bare `-` or `- # comment` step ([SeqScan.h](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/core/SeqScan.h#L99) → [SequencePlayer.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/core/SequencePlayer.cpp#L128)), a comment-only sequence header (`# generated...` passes `find_first_not_of(" \n#")` at [SequencePlayer.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/core/SequencePlayer.cpp#L55)), and an empty/comment-only `/data/module.yaml` ([main.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/main.cpp#L103) boot loop); fix `yamlLoad` by loading `YAMLNode` first and rejecting `node.isNull()` before `deserializeYml_JsonObject`.
  - 4. Missing test proof in [check_qemu_firmware.py](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/qc/checks/check_qemu_firmware.py#L141-L151): `wait: 0.2` truncates to `0` ms (`v.as<long>()`) and nothing proves a step after the broken step actually runs (stopping the whole show would still pass); test a verifiable post-skip step plus bad-header and comment-only/bare-dash cases.
  - 5. Incomplete plan in [lab-nong-1224.md](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/handoff/tasks/lab-nong-1224.md#L1-L54): "remaining robot tests" lists no concrete tests or acceptance criteria, `Requirements`/`Facts found`/`Next` are blank templates, and `--changed` / OTA-size checks (`check_ota`, `check_firmware_build`) are omitted before flashing nong 67.
