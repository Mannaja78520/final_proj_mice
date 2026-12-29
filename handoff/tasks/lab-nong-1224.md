# Lab 2026-12-24: fix the show-crash and finish the Nong tests

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 13:52 +0700
Branch: claude/lab-nong-1224
Last commit: 4f1a4877
Plan: -

## Goal
User 2026-12-24 (lab, project chat): test everything on the real Nong (id 67) and fix what breaks. First: the 2026-12-23 show crash.

## Requirements and decisions
- 2026-12-24, user, project chat: test everything on the real Nong 67 and fix what breaks. Arm motion is allowed (standing permission 2026-12-17).
- 2026-12-24, user: camera is the PC's FHD Camera only, never a phone camera.
- 2026-12-23, repo rule: firmware boots in QEMU before it is flashed.

## Doing now
Fix the reboot on an unreadable sequence step: firmware/src/core/YamlSafe.h, SDStore.cpp, SequencePlayer.cpp. Checked by check_seq_steps, check_qemu_firmware (boots the image, plays a broken step), then OTA and the same broken file on the real robot. Then the remaining robot tests; raw numbers go to docs/experiments/experiment-records.md.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: bae858f0

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `docs/CHANGELOG.md` | - | modified | not run | 0925eb0b |
| `docs/changelog/entries/2026-12-24-seq-bad-step.md` | - | added | not run | 38632683 |
| `docs/experiments/experiment-records.md` | - | modified | not run | uncommitted |
| `docs/systems/fw-core.md` | - | modified | not run | 0925eb0b |
| `firmware/src/core/SDStore.cpp` | - | modified | not run | c8c65b60 |
| `firmware/src/core/SequencePlayer.cpp` | - | modified | not run | 0925eb0b |
| `firmware/src/core/YamlSafe.h` | - | added | not run | c8c65b60 |
| `qc/checks/check_qemu_firmware.py` | - | modified | not run | 4f1a4877 |
| `qc/checks/check_seq_steps.py` | - | modified | not run | 4f1a4877 |

<One latest row per owned source/generated/test/config/doc file, including additions,
deletions and renames. Use exact paths; link evidence and label quick/full or
simulated/hardware. Do not attribute other owners' edits. No edits: say so.
For this handoff file itself, Commit may be `this checkpoint`.>

## Facts found
- Root cause was read, not guessed: CRASH? on nong 67 was saved and decoded with the matching ELF (`.local/crash_1224/`): __cxa_throw <- YAMLNode::loadString <- SequencePlayer::loop. The older "cause is unknown" row in experiment-records predates that decode.
- Second panic (plan review round 1): a document with no content has a NULL root and YAMLDuino dereferences it. Reproduced on QEMU (Guru Meditation LoadProhibited) with a comment-only step and with a comment-only header; fixed in firmware/src/core/YamlSafe.h.
- check_qemu_firmware now runs a step after the broken and empty ones and checks the pose it sets.

## Done
- 0925eb0b try/catch: check_qemu_firmware, peripherals, bus passed; OTA to nong 67; a broken step did not reboot it.
- Lab run 2026-12-24: joints, 4 shows, 5 sequences, audio status, bad-file tests passed on nong 67; raw numbers in docs/experiments/experiment-records.md. c8c65b60 flashed.
- c8c65b60 empty documents: 123 checks passed (3 QEMU checks, check_firmware_build, check_ota); not yet flashed.

## Next
1. Push and draft PR; merge needs the other-vendor approval.
2. RS485: user checks the A/B wires between the CH340 adapter and Nong, then `#67 PING` on COM9.

## Blocked
- Second board, gachapon, ears and eyes are not on the bench: not tested.

## Plan review
- Round 1, gemini: CHANGES
  - 1. Wrong root-cause assumption: [experiment-records.md](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/docs/experiments/experiment-records.md#L4208-L4218) shows `show_en_s.yaml` crashed 1 of 2 runs with no backtrace (`cause is unknown`), so a static broken YAML step cannot explain it; read `CRASH?` on nong 67 before rebuilding/OTA overwrites the matching ELF or core dump, and remove the unverified 2026-12-23 claim from [YamlSafe.h](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/core/YamlSafe.h#L2-L4) and [2026-12-24-seq-bad-step.md](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/docs/changelog/entries/2026-12-24-seq-bad-step.md#L8).
  - 2. Uncaught NULL-deref crash remains in [YamlSafe.h](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/core/YamlSafe.h#L10-L20): on empty, whitespace, or comment-only YAML, libyaml returns `1` with `root == NULL` ([loader.c](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/.pio/libdeps/mice_nong/YAMLDuino/src/libyaml/loader.c#L102-L105), [api.c](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/.pio/libdeps/mice_nong/YAMLDuino/src/libyaml/api.c#L1192-L1201)), and YAMLDuino dereferences `yamlNode->type` without throwing ([ArduinoYaml.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/.pio/libdeps/mice_nong/YAMLDuino/src/ArduinoYaml.cpp#L1044), [ArduinoYaml.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/.pio/libdeps/mice_nong/YAMLDuino/src/ArduinoYaml.cpp#L1268-L1284)), causing a CPU panic `try/catch` cannot catch.
  - 3. That NULL deref is reachable on three live paths: a bare `-` or `- # comment` step ([SeqScan.h](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/core/SeqScan.h#L99) → [SequencePlayer.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/core/SequencePlayer.cpp#L128)), a comment-only sequence header (`# generated...` passes `find_first_not_of(" \n#")` at [SequencePlayer.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/core/SequencePlayer.cpp#L55)), and an empty/comment-only `/data/module.yaml` ([main.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/main.cpp#L103) boot loop); fix `yamlLoad` by loading `YAMLNode` first and rejecting `node.isNull()` before `deserializeYml_JsonObject`.
  - 4. Missing test proof in [check_qemu_firmware.py](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/qc/checks/check_qemu_firmware.py#L141-L151): `wait: 0.2` truncates to `0` ms (`v.as<long>()`) and nothing proves a step after the broken step actually runs (stopping the whole show would still pass); test a verifiable post-skip step plus bad-header and comment-only/bare-dash cases.
  - 5. Incomplete plan in [lab-nong-1224.md](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/handoff/tasks/lab-nong-1224.md#L1-L54): "remaining robot tests" lists no concrete tests or acceptance criteria, `Requirements`/`Facts found`/`Next` are blank templates, and `--changed` / OTA-size checks (`check_ota`, `check_firmware_build`) are omitted before flashing nong 67.
- Round 2, gemini: CHANGES
  - 1. Wrong command in [lab-nong-1224.md](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/handoff/tasks/lab-nong-1224.md#L55): `MUSIC?` does not exist in [commands.json](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/config/commands.json#L94-L105), [CommandRouter.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/core/CommandRouter.cpp), or [NongModule.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/modules/nong/NongModule.cpp#L1027-L1032) and returns `ERR unknown cmd: MUSIC?`; verify `PLAY <file>` (`OK playing`) and `INFO` `module.audio.playing` ([NongModule.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/modules/nong/NongModule.cpp#L1105-L1108)) instead.
  - 2. Wrong test order in [lab-nong-1224.md](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/handoff/tasks/lab-nong-1224.md#L50-L54): step 1 runs all joints, 5 sequences, and 4 shows on old commit `0925eb0b` (missing the NULL-root fix) and only OTAs `c8c65b60` in step 2; flash `c8c65b60` before step 1 so the robot run and `experiment-records.md` prove the shipped binary.
  - 3. Redundant double parse in [YamlSafe.h](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/src/core/YamlSafe.h#L15-L19): `YAMLNode::loadString` parses the YAML and discards it, then `deserializeYml` calls `YAMLNode::loadString` a second time ([ArduinoYaml.cpp](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/firmware/.pio/libdeps/mice_nong/YAMLDuino/src/ArduinoYaml.cpp#L1279-L1284)); keep the `YAMLNode` and pass it to `deserializeYml_JsonObject` once to halve parse time and heap churn under the router lock.
  - 4. Missing test coverage: [check_qemu_firmware.py](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/qc/checks/check_qemu_firmware.py#L156-L166) ignores the `MOVE bad2.yaml` reply (`b.write`) and still omits a malformed/throwing sequence header (`SDStore::parseYaml` → `ERR cannot parse`); [check_seq_steps.py](file:///E:/final_proj/MICE/mice_system/.staging/lab-nong-1224/qc/checks/check_seq_steps.py#L61-L65) only guards `deserializeYml(` and `catch`, not direct `YAMLNode::load*` callers or the NULL-root check.

Answer to round 2: 1 and 2 applied to Next. 4 applied to the checks (MOVE reply, broken header, YAMLNode callers, NULL-root guard). 3 not applied: a single parse needs the library's internal converter; steps are under 1 KB and the second parse is left in place (time cost not measured).

check_qemu_firmware failed twice on the new broken-header case. Wrong idea: the reply of MOVE arrives before the log line. Real error: wait_for matched half of the reply line, so the next cmd() read the tail "(memory)". The firmware reply was correct. Fix: wait for the whole line.

Plan decision: claude - go on. Round 2 points 1, 2 and 4 are applied; point 3 (parse once) is not, because it needs a library-internal call and the gain is not measured.

## Gemini code review 2026-12-24 (PR 666)

- Verdict CHANGES. Fixed: deep nesting, self-alias and non-scalar keys rebooted the board (bounded tree walk in `YamlSafe.h`), double parse, `loadYaml` on a directory, static check missing other library entry points, weak QEMU asserts.
- Not changed: no size cap on settings files read by `loadYaml` (files are small; not reproduced).
- STUCK note: QEMU check failed twice. Wrong idea: the fix did not work. Real cause: `check_qemu_firmware` boots the already built image, and it ran before `check_firmware_build` rebuilt, so it tested the old code. Build first, then run QEMU.

## Simulation run and what is left for the real hardware (2026-12-24)
User, project chat 15:49: switching the real robot off to work on the power; says they now know everything works; test everything that needs no real hardware first.

Simulated, from main at fc8177be, on this PC:
- Every firmware env builds (check_firmware_build, check_build_split: 70 passed).
- Full QC: 15420 passed, 3 failed (2 in check_ota, 1 timing check in check_qemu_census) while other QC runs were on the machine. Both files rerun alone twice: 59 passed, 0 failed. check_safe_motion failed in the parallel run and passed alone.

Try on the real robot when it is on again (not run since):
- Flash the current build (the robot runs c8c65b60, without the YAML depth limit).
- RS485 through the COM9 adapter: silent both ways, cause not known.
- Sound: en.mp3 played at max volume, not confirmed heard.
- Second board, ears, eyes. Gachapon is in its own thread.

## gacha-1 motor tests, stopped when the user left the lab (2026-12-24 ~20:56 +0700)
Fix work belongs to the "Set up gacha ESP from hub" thread (worktree .staging/gacha-bench, branch claude/gacha-bench). Board http://192.168.137.231 (id 85), login with robot_login.py.
- First flashed build md5 d553d26e: dispense 1 (2 slots) done on the magnet; dispense 2 jam (1 magnet, ended off the magnet). User saw the wheel reverse past the magnet.
- Second build md5 d4d5ad5c: dispense 1 jam, 0 magnets, 5305 ms. User: the wheel did not turn, and power had dipped just then, so this run proves nothing.
- Retest of d4d5ad5c did not start: the board no longer answered. No motor command was sent.
- Next time: check power, rerun d4d5ad5c (first dispense, then 5 more, all done and at_hall=true), then GHOME with the user turning the wheel off by hand first.
