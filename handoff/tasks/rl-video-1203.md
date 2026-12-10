# RL from four multi-view dance videos and old baseline
Owner: gemini
Updated: 2026-12-11 00:29 +0700
Lease-until: 2026-12-11 01:14 +0700
Conversation: 035bce1b-ad62-44a8-a7d5-b790b6fb569f
Status: doing
Branch: task/rl-video-1203
Baseline: 40bcd8ac
Plan: rl-video-1203 (system)
Last commit: this checkpoint

## Goal
Simulate MICE Voice end to end using recorded speech: transcribe with the existing MICE recognizer, compare synchronized four-camera inputs, derive a clearly simulated FAQ from verifiable speech, test question-to-answer behavior, and record timestamps, uncertainty and failures; train and evaluate RL from the four songs in E:/final_proj/mice/video, compare old results and previously missed moves; deliver validated improvements. Continue after usage limits via existing handoff rules.

## Doing now
Completed the two 2026-12-11 items (Nong Studio per-motion over-acceleration tick with soft/hard limits + 4-lang Help + sabotage-proven QC, and Entaneer video-following candidate rebuild/validation); running final scoped QC and pushing WIP checkpoint.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| docs/systems/studio.md | refresh generated subsystem index | doing | generated registry check and docs QC passed | this checkpoint |
| docs/systems/motion-smooth.md | refresh generated subsystem index | doing | generated registry check and docs QC passed | this checkpoint |
| docs/systems/agents.md | refresh generated subsystem index | doing | generated registry check and docs QC passed | this checkpoint |
| docs/systems/hub-always-on.md | refresh generated subsystem index | doing | generated registry check and docs QC passed | this checkpoint |
| docs/experiments/experiment-records.md | 2026-12-11 Studio over-accel & Entaneer candidate receipts | done | private MuJoCo + Studio validation receipts | this checkpoint |
| nong/main_python_set_nong/web/app_parts/over_accel.js | per-motion soft/hard over-accel policy and real-module confirm | done | check_over_accel 25/25 + 3/3 sabotage | 1a173599 |
| nong/main_python_set_nong/web/html_parts/sequence.html | per-motion over-accel tick in Timing card | done | build_web + check_over_accel | 1a173599 |
| nong/main_python_set_nong/web/html_parts/video.html | per-motion over-accel tick on Video page | done | build_web + check_over_accel | 1a173599 |
| apps/studio/help/{en,th,zh,ja}.html | 4-language Help for over-accel soft/hard limits | done | check_over_accel | 1a173599 |
| main_python/web/help/parts/nong.html | Hub Help for over-accel soft/hard limits | done | build_web + check_over_accel | 1a173599 |
| qc/checks/check_over_accel.py | regression + soft/hard + real-module confirm QC | done | 25/25 + 3/3 sabotage caught | 1a173599 |
| docs/changelog/entries/2026-12-11-studio-over-accel-tick.md | changelog entry for Studio over-accel tick | done | changelog build | 1a173599 |
| handoff/tasks/rl-video-1203.md | task and continuation | doing | handoff QC 226/0 | this checkpoint |
| tools/limitwatch/lease_dispatch.py | protect live leases, IDs, status and refused pushes | doing | fake probes only; real status/reservation and QC pending | 1843f2c1 |
| tools/limitwatch/watcher.py | stale-limit and queued-resume guards | doing | fake claim refusal prevents launch; all real resumes and long-handoff deliberately wait until activity verifier is implemented; QC not run | 1843f2c1 |
| tools/limitwatch/brief.py | branch-aware task lookup and resume checks | doing | real worktree lookup passed; source/remote guards use fakes; QC not run | d28d437f |
| qc/checks/check_ai_watch_lease.py | lease, queued resume and worktree regressions | doing | syntax only; shared QC not run | 1843f2c1 |
| qc/checks/check_ai_watch.py | stale/resume/scoped-event regressions | doing | rewritten for new flow; syntax only, QC not run | 723ac96a |
| qc/checks/check_ai_fallback.py | guarded three-AI fallback and limit preservation | doing | 16/16 standalone fake assertions; shared QC pending | this checkpoint |
| main_python/web/help/parts/hub.html | explain safe continuation | doing | build completed; QC pending | c2066b67 |
| main_python/web/help.html | generated Help | doing | rebuilt; QC pending | c2066b67 |
| docs/CHANGELOG.md | generated changelog | doing | rebuilt; QC pending | 5d97c646 |
| docs/changelog/entries/2026-12-03-ai-watch-safe-resume.md | watcher changelog | doing | generated; QC pending | 5d97c646 |
| docs/experiments/experiment-records.md | isolated preflight and safety-guard probes | doing | fake probes recorded; real activity and QC not run | 9cfedd9b |
| _out/rl-video-1203/ffprobe.json | private header inventory | done | 30/30 audio present | private |
| _out/rl-video-1203/voice-isolated/batch_voice.py | hash, extract, transcribe batch | doing | 30/30 actual hashes match; transcription not run | private |
| _out/rl-video-1203/voice-isolated/hashes.json | source clip integrity evidence | done | 30/30 match manifest | private |
| _out/rl-video-1203/voice-isolated/origins.json | clip audio/video stream start offsets | done | 30 header probes; range -0.0713 to +0.3599 s | private |
| _out/rl-video-1203/voice-isolated/reference-audio-hashes.json | four song source fingerprints | done | 4/4 hashed; no expected hashes supplied | private |
| _out/rl-video-1203/voice-isolated/decode-probe.wav | first second of real clip audio | done | decoded 0.842125 s; no transcription | private |
| _out/rl-video-1203/voice-isolated/align_audio.py | candidate audio alignment | doing | 24 real candidates computed; validation pending | private |
| _out/rl-video-1203/voice-isolated/alignment-candidates.json | camera and song timing candidates | doing | 24 computed; ambiguous peaks not accepted | private |
| _out/rl-video-1203/voice-isolated/alignment-window-checks.json | fixed three-window timing evidence | done | 24 candidates assessed; not human-reviewed | private |
| _out/rl-video-1203/voice-isolated/timing-preflight.md | readable timing candidate report | done | 24 rows generated from evidence; not accepted as ground truth | private |
| _out/rl-video-1203/voice-isolated/audio-file-ledger.csv | individual extracted audio paths and hashes | done | 354 unique files exist/nonempty; content not rehashed | private |
| _out/rl-video-1203/voice-isolated/validate_alignment.py | fixed-window timing evidence helper | done | 24/24 candidate windows computed | private |
| _out/rl-video-1203/pose_extract.py | adapter for previous pose detector, per camera | prepared | syntax only; real pose extraction not run | private |
| _out/rl-video-1203/voice-isolated/launch_cpu_voice.py | isolated CPU Voice launcher | prepared | lazy CPU models; service not started | private |
| _out/rl-video-1203/voice-isolated/smoke_cpu_voice.py | one-segment isolated service smoke | prepared | 4.46 s real clip selected; PID/port, RAM and 5-minute guards; not run | private |
| _out/ai_watch/state.json | reconcile two dead running jobs to unknown | done | 2/2 unknown; watcher OFF; all other values unchanged | private |
| _out/ai_watch/state.before-stale-reconcile-20261203-113700.json | backup before status correction | done | exact original bytes retained | private |
| _out/rl-video-1203/voice-isolated/config.json | isolated Voice config | prepared | synthetic /ask server only; real recognizer not run | private |
| _out/rl-video-1203/voice-isolated/faq.json | empty simulated FAQ store | pending | clip-derived entries not yet available | private |
| _out/rl-video-1203/voice-isolated/resource-settings.json | isolated CPU resources | prepared | schema validated; 2 threads, 1 worker, 2 GiB reserve; no model run | private |
| _out/rl-video-1203/voice-isolated/faq-preflight.json | synthetic FAQ preflight | done | exact / unmatched / empty cases | private |
| _out/rl-video-1203/voice-isolated/faq-incomplete-preflight.json | synthetic incomplete and wrong-entity FAQ | done | incorrect blue-room answer for incomplete and red-room questions | private |
| _out/rl-video-1203/watcher-probe/live-lease-probe.json | live-lease simulation | done | PR #329 attempted forced claim; claim stubbed | private |
| _out/rl-video-1203/watcher-probe/expired-limit-probe.json | stale-limit simulation | done | past-due job created; no launch | private |
| _out/rl-video-1203/watcher-probe/task-discovery-probe.json | branch discovery simulation | done | root failed, worktree found target | private |
| _out/rl-video-1203/watcher-probe/queued-resume-probe.json | queued resume simulation | done | fake launcher reached without task or lease check | private |

## Facts found

- E:/final_proj/mice/video/README.md: 30 clips; 4 songs, 6 short unknown; per-song audio, 23 Nov cameras not synchronized and labels are backgrounds.
- handoff/tasks/rl-quality-playlist-1030.md: six prior deliverables and unresolved human/3D/beat and crossing limits; retain old baselines and checkpoints. Prior output requires actual rounded YAML and continuous limits checks before delivery.
- Main checkout is dirty and behind origin; isolated worktree from origin/main preserves other work. AI_RULES.md absent both main and origin/main.
- PC assistant keep-running check reports on; ai_watch config scans Codex rollout files and auto_resume=false means it must launch the resume itself. No running ai_watch process found and actual desktop-chat detection/resume is unverified; do not assert it works.
- Voice service PID 45284 occupies GPU; do not stop it. Multiple qc/run_qc.py processes active; avoid heavy processing during QC.
- 2026-12-03: manifest inventory: 30 distinct clip paths and well-formed unique SHA-256 strings; all clips and nonempty reference-audio paths exist. Hash contents NOT checked (~10.17 GB); wait until QC is free. Six song/take groups have four clips; two short-clip groups have three.
- PR #329 merged at 00c221f7 and was merged into this worktree. Earlier head 8e0ab74a was probed; WIP safety work now exists on this task branch and must not be activated/promoted before completion and QC. PC assistant keep-running remains on.
- ffprobe read headers of all 30 clips: 30/30 succeeded, all have an audio stream; private output E:/final_proj/mice/mice_system/_out/rl-video-1203/ffprobe.json. No transcription or hash verification yet.
- PR #329 head 8e0ab74a: isolated mocked probes show an unavailable owner with a live lease reaches force_release_limited=True, and an already expired short limit creates a past-due resume job. No real claim or launch; evidence _out/rl-video-1203/watcher-probe/{live-lease-probe,expired-limit-probe}.json. Dispatcher scans only its configured repo_root/handoff/tasks: branch-only task discovery remains unproven.
- Voice: apps/voice/service.py accepts --config, --faq and --port; /transcribe accepts audio bytes and /ask takes JSON. Brain still uses shared GPU scheduler/resources; isolate config, disable face/TTS/network and do not run models during QC.
- RL baseline: .local/rl_playlist_1030/delivery_available_1101/ and results/come-four-view/arm-clearance/; metrics tools/rl_compare/metrics.py and studio_eval.cjs. Come 41/49 retractions, 77/99 lifts, 54/66 lowers at 0.30 s; overhead X remains. Do not compare across different reference/mask/rig.
- Isolated /ask preflight with a synthetic English FAQ: exact match returned FAQ (score 1.0), unrelated question returned local-model-disabled error, empty question HTTP 400. No audio or model used; _out/rl-video-1203/voice-isolated/faq-preflight.json. This is not the requested clip-derived FAQ test.
- branch discovery synthetic test: repo-root find_tasks did not find this task and returned six other files; worktree found the named task. _out/rl-video-1203/watcher-probe/task-discovery-probe.json.
- Private audio harness syntax-checked, then 1 synthetic clip hash/extract/HTTP upload passed with a fake recognizer. Candidate alignment recovered +4.0 s and -7.0 s on synthetic shifted features; actual clips still unprocessed. Six other_short_clips excluded from camera alignment because they are not established synchronized takes.
- Synthetic FAQ risk: English blue-room FAQ answered "where is" at 0.80 and "where is the red room" at 0.88 with blue-room answer; "where is the blue" 0.87 also answered. This is fixture evidence, not measured Thai clip performance. PR #334 FAQ-strict remains OPEN (head 15510a3e); evaluate its scope without taking its files.
- Old pose extractor .local/cheer_rig_1027/extract_raw.py uses fixed image-position anchors from earlier footage; must evaluate on new footage rather than assume identities transfer. New per-camera adapter is syntax checked only; do not fuse or train before alignment/identity review.
- PR #329 merged at origin/main 00c221f7; reconciled into this branch. Two safety guards implemented in own worktree: live lease checked under lock, stale short limit ignored. Isolated probes pass; QC/sabotage and remaining queued-job/worktree protections not yet run or complete.
- Added session_task lookup over checked-out worktrees using exact conversation, provider, task status and checked-out branch. Real read-only probe located this worktree and returned none for an unknown conversation. Not yet connected to dispatch; ambiguity and stale remote checks remain.
- WIP only: watcher refuses unbound queued jobs and waits for live leases, unknown/Desktop activity, dirty or stale/unreachable remote. Fake CLI launch 1/1 and refused lease publication blocked launch; actual lease publication/CLI flow not yet tested. Provider session activity cannot yet be verified reliably, so all real resumes deliberately wait (the successful CLI case used an injected fake verifier). Legacy long handoff is temporarily blocked pending a safe replacement; do not enable or promote. Existing check_ai_watch expects old behavior and requires reconciliation; no checks disabled or claimed passed. PR #329 wrote placeholder Conversation IDs for dispatched workers; WIP now refuses reassign/return without an injected reservation function. Real provider-backed reservation/capture still needs design and verification before takeover. A refused push now retains the local claim for reconciliation without git reset; fake probe passed.
- Provider availability: `agy` and `codex` are on PowerShell PATH; `claude` and `gemini` commands are not. Desktop session metadata says source vscode / originator Codex Desktop; local app-server daemon control socket could not be reached. Treat Desktop activity as unknown, not idle.
- Local Git fixture verified clean published HEAD accepted; dirty and unpushed commits refused. Ambiguous duplicate conversation/worktree matches refused; synthetic future limit resolved the correct task/worktree without launching. All provider activity verifiers currently fail closed; not production-ready.
- Fake lock-race test: lease turned live during lock acquisition was refused with zero git calls. Added corresponding QC assertion; shared QC and sabotage remain unrun.
- Real input verification: all 30 clip SHA-256 hashes matched the manifest in one pass; private hashes.json. Reference-audio hashes not supplied or verified.
- WIP status checks now require an injected read-only probe and never resume the live conversation or write its task. Simulated callback used exact ID, launched nothing and preserved task bytes. A real external status adapter is still missing.
- Local Codex app-server schema in _out/rl-video-1203/app-server-schema: thread/start returns a generated thread ID before separate turn/start, and thread/read exposes active/idle. This is schema evidence only: Desktop server socket access, persistence, exact activity semantics, lease atomicity and other providers are unverified. App connector read_thread reported this conversation active without messaging; external watcher cannot yet use that connector.
- Fake dispatcher simulation: expired Codex lease -> Gemini, no return while Gemini lease live, return after expiry, each 1/1. Fake registry/Git/conversation IDs/launcher only; real reservation, activity detection and worktree integration remain incomplete.
- Added focused QC assertions for exact/ambiguous/missing worktree matches, fake lease race, queued identity and safe status; tests not run while shared QC is active. The older check_ai_watch must be reconciled with the new safe handoff behavior before full validation.
- Real timing preflight: first clip audio starts 0.157896 s after video; first 1 s media interval yields 0.842125 s audio. All 30 audio/video start offsets nonzero (range -0.0713..+0.3599 s). WIP alignment candidates correct stream origins; transcription windows have ±1 s approximate margin until manually verified.
- Four reference MP3s fingerprinted (13.58 MB total); manifest contains no expected hashes. Alignment helper now accounts for stream origins and produces camera-to-song as well as camera-to-camera candidates; synthetic audio feature extraction 24 x 10 passed, actual alignment not run.
- Fake reservation failure now fails closed without changing the task, Git calls or launching a worker (1/1). Real reservation is still unimplemented.
- Isolated local bare-Git test: published claim succeeded 1/1; after a second clone advanced origin, push was rejected and local claim commit plus remote work remained intact; no reset or worker launch. Provider IDs synthetic.
- Audio scripts hardened after bounded read-only review: failures persist and retry, segment/config fingerprints gate reuse, stale/partial extraction rejected, and endpoint PID must match isolated launcher. Fake endpoint/identity tests passed; real service not started. Alignment rejects insufficient overlap. Prior 30/30 hash pass predates size/mtime receipt hardening, so repeat once before extraction.
- WIP race guards recheck owner/conversation/branch under the claim lock and refuse a resume if its log grows during publication. Both fake race probes blocked, no worker launched; published lease in the latter case requires reconciliation. Shared QC still unrun.
- Read-only watcher audit found the prior dispatcher did not pass reserved ID into its launcher or verify worktree branch. WIP now requires an injected ID-bound launcher and checks branch/clean state/remote head under claim lock; fake probes passed, but real launcher/reserver and branch-aware dispatcher are not implemented. Transcript guard also rejects growth, same-size tail rewrite and missing log. No shared QC run.
- WIP reassign/return requires a launcher explicitly bound to the reserved ID and a clean, matching, published worktree branch. Wrong-branch fake blocked before reservation/Git/launch (1/1). Actual provider adapter remains missing and the overall watcher remains OFF.
- User reported no return after hit limit. Live AI Watch OFF; its state lists two running resumes whose PIDs are gone. Recovery tested on a copy, then production state corrected: both unknown, no dispatch; original bytes backed up and all other values checked unchanged. Exit 1 -> failed, 0 -> done, no exit code -> unknown in fakes. Actual watcher remains OFF; full QC and real continuation not verified.
- Rehashed all 30 source clips with size/mtime receipt (30/30 match), extracted all 30 to immutable hashed audio segments, and computed 24 camera/song alignment candidates. Not yet accepted: some song peaks are close to alternatives; fixed-window validation next.
- Real audio: rehash 30/30 with size/mtime; 30 clips extracted to 354 hashed segments (5090.45 s). Computed 18 camera-pair plus 6 song-reference candidates and checked 3 fixed windows each. มช.รำลึก 2122 vs song weak/ambiguous (0.134 peak, 0.004 margin; windows -0.011/0.109/0.098). None accepted without further verification; no speech or pose run yet.
- Segment windows now estimate video time from stream offset plus cumulative measured decoded durations, instead of n*15; source PTS gaps and word timestamps remain unverified. Batch code participates in its own output fingerprint to prevent stale timing reuse.
- WIP long-limit events now bind a unique conversation/task/worktree and use a scoped dispatcher. Local bare-Git simulation with fake provider callbacks: active original blocks, idle reassign pushes reserved ID, live/active fallback blocks return, idle return pushes original ID. An initial dirty fixture correctly blocked; corrected fixture passed. No real status/reservation/launcher adapters exist, old watcher check has been rewritten for event-bound behavior but is unrun; QC/sabotage unrun, watcher OFF.
- Scoped handoff now rechecks both conversations and original transcript immediately before fake launch; simulated source change during claim blocked launch and retained lease (1/1). Matching QC assertion added but not run.
- WIP resume acquires an exclusive activity lock before lease publication; foreign/unknown locks are preserved and block work. Fake fixture passed; actual handoff worker lifecycle/activity-lock tracking and recovery of stale owned locks remain unimplemented. Do not enable watcher.
- Read-only WIP audit found long-limit handoff bypassed lifecycle activity tracking. It now fails closed unless an injected tracker wraps the action; no real tracker exists. Prior-instance lock recovery and changed-original-transcript reconciliation also remain unresolved. Watcher OFF; do not promote.
- Private transcription cache fingerprint now includes config, source code, faster-whisper version and cached model revision/size/mtime; digest constructed successfully without loading a model. Model weights were not fully hashed.
- Real read-only Desktop status probe: app connector reports this conversation active; independent local codex app-server thread/read for the same ID returns notLoaded. No new thread or prompt, own probe process terminated. `notLoaded` is not evidence of idle; a supported shared-status bridge is needed before safe external watcher resume.
- Watcher registry currently names `gemini-4-neon-high`, while config/ai_model_tiers.json hard tier names `gemini-4-neon-medium`; reconcile model routing to the existing single source before enabling real fallback. No global model settings were changed.
- Read-only lookup against this Desktop conversation’s actual rollout found the named rl-video-1203 task in its correct worktree (1/1); no prompt or dispatch. Other transcript histories and status/activity verification remain unproven.
- The old fallback checks were replaced by guarded three-AI fixture coverage per Dec 2 rules. Shared QC and sabotage still pending.
- WIP watcher now records one explicit wait reason if a handoff lifecycle tracker is missing (fake check: 1 notice, 0 dispatch). No provider adapter, live watcher or shared QC run yet.
- Production `.local/ai_active.lock` exists, untagged, tool codex, since 02:41:19 +0700 matching old job starts within ~1 s. This is correlation, not proof of release; left untouched. WIP correctly blocks unowned locks; design safe reconciliation before enabling.
- Read-only fallback review: legacy check expects an unbound immediate job and dereferences None on the new path. Preserve ordered fallback, resets, full/small scope, exclusive editor and safe hand-back in equivalent guarded tests. WIP dispatcher uses ai_agents fallback_order (missing gemini_argon) and does not include ai_watch scope_small in the Gemini prompt; reconcile both before enabling. No QC run.
- Dec 2 board/model-tier rules supersede the legacy November four-provider order for the guarded path. Standalone fake checks: fallback 16/16, lease 55/55. Stale events and cheap pings preserve a live limit, and Gemini hard model matches the tier config. No real watcher or shared QC run. Terra timing review prioritizes CMU 21:22 reference, La Phuping reference and both stairs/glass pairs; fixed windows alone cannot prove drift.
- 72 paired listening windows prepared from existing offsets; 14 priority. See private paired-listening-review.csv. Queued watcher resumes now wait for a later confirmed reset; production not enabled.
- Isolated replay_faq_audio.py prepared for manually verified clip cases; 9/9 response-verdict fakes. Pose pilot adapter rejects failed seeks, input changes and truncated extraction; records decoder timestamps separately. Syntax only, no model or RL run.
- Codex daemon version probe could not connect to the absent control socket on this Windows PC. Desktop app-server is owned by ChatGPT and no provider bridge was enabled. Queued resume persists launching state before attempting a worker; ambiguous outcome blocks another worker. Standalone fakes: fallback 16/16, lease 57/57.
- Long limits with a known reset can queue the same original conversation if handoff never occurs. A tracked reassignment supersedes that queued resume. Standalone fake coverage: fallback 18/18, lease 57/57; this does not establish production provider integration.
- Camera diagnostic added 108 measured windows across 36 pairs; max local residual 0.10 s, some low peaks. Midpoint stills inspected 24/24; CMU 21:22 target dancer partially occluded in glass-wall view. Matching old audio independently rehashed for Come and Entaneer only; old R4 deliverable is MPC. No full-time sync or model run.
- Old defect review: Entaneer raised-arm observation visible near the provisional song time; Come overhead appears at nearby repeated poses, not at the provisional exact event. Four single-frame CMU group tracking seeds recorded for review. No new RL scores.
- Local-only progress page at results/rl-video-1203/index.html, entry from results/index.html and local catalog generator. 2/2 navigation links checked. No old result/bundle change. Scheduler updates the report when verified results change. Raw evidence/local media remain untracked.
- Found archived Come Nov 7 pose observations for same four manifest filenames, 330 samples/camera at 15 Hz spanning nominal song 96–117.933 s. Current file fingerprints checked; archive did not save original source hashes. Reuse only as declared cached pilot after confirming identity/clocks; rear arm visibility is poor. See private come-pose-cache-preflight.json.
- Independently reconstructed the saved Come replay clock slice and velocity/acceleration from all 1,101 archived 50 Hz motion samples; exact match to stored figures. This certifies archive consistency only.
- Clip 0 paired CPU/CUDA audit: 8/8 same outcome type, 6/8 same normalized transcript. Listen first at approximate video 15.18–30.17 s and 30.17–45.17 s where text differs. Private clip-00-cpu-cuda-overlap.json.
- 10:40 follow-up: Diagnostic pose agreement by common video clock: 227/423 angles available in at least two views were within a 20-degree screening threshold. By song: CMU 58/105, Come 57/107, Entaneer 63/113, La Phuping 49/98. Do not treat this as calibrated 3D or as a validated training reference. Local report links both the pose visual and five Voice listening samples. The current agent runtime cannot listen to the clips, so keep real FAQ literals unverified. An isolated real-audio replay with an empty FAQ timed out on its first cold request. The guarded retry exited 0: two real clip segments reached /ask and returned the expected controlled no-answer response; one returned no words and skipped /ask. The receipt records real WAV hashes. Matched known-answer and incomplete-speech tests still need manually verified reference utterances.
- 10:56 baseline replay: MuJoCo headless on the actual archived YAML+rig for Come and Cheer and Entaneer the First (one simulated robot, default lag factor 1). Both completed, zero reported collisions and zero added playback time. Come 169.28 s / worst follow 16.04 deg and Entaneer 190.56 s / 14.98 deg. Raw baseline receipts are in private voice-isolated/archive-baseline-sim; retain the same simulator and settings for comparison. No new policy, motion validation or hardware run.
- 11:11 scalar RL pilot: trained tabular Q-learning on diagnostic elbow angle segments with each song held out in turn. 53 held-out samples total. MAE direct tracking vs RL: CMU 4.24/3.807, Come 2.234/4.234, Entaneer 1.719/3.668, La Phuping 1.776/2.352 degrees. RL beat direct tracking only on the small CMU slice. Private pose-elbow-rl-pilot.json records geometry scope, comparator and learned command traces. This controller runs in a scalar model, with no retargeted robot or full-song temporal comparison. Do not substitute this test for the release requirements.
- 11:26 guarded watcher QC: check_ai_watch, check_ai_watch_lease, check_ai_fallback and check_handoff_lease passed 124 assertions, 0 failed (6.3 seconds) in worktree using native QC lock and BRIDGE. The private focused-watcher-qc-20261204-1126-detail.log records the check set. This is simulated coverage, real provider activity/reservation and dispatch are pending. Watcher remains off. No model or worker chat launched. An earlier help probe unexpectedly started an owned broad QC run; stopped it and verified the worktree clean before focused QC.
- 11:42 defect alignment follow-up: archived board-clock geometry verified at music 106.139 s for Come and 100.867 s for Entaneer. Extracted four additional aligned Entaneer views (121 frames) and visually selected the lead dancer at each midpoint. Two views with visible right arm gave 130.7/163.4 deg upper-arm elevation estimates around the prior defect; the old commanded robot geometry gave 95.3 deg. Camera estimate and source clock remain diagnostic. At the mapped Come time the new take shows a near-horizontal reach rather than the original overhead pose; do not use this mismatch as a scored comparison. Private overlay and measurement receipts are in the local report. No new full-motion comparison.

- 2026-12-11 Studio over-accel tick & Entaneer rebuild: added `over_accel.js` + Sequence/Video checkboxes + YAML `allow_over_accel: true` + project persistence + 4-lang Help + changelog + `check_over_accel` (25/25, 3/3 sabotages caught). Real servo angular acceleration spec is unknown (not in PDI-1181MG/MG90S/TianKongRC datasheets or bench-measured; shoulder gears fatigue SF ~1.19), so Studio allows soft over-accel in preview/export without extra confirm when ticked, but requires explicit user-present confirm on a real module whenever hard accel is unknown/exceeded or hard speed is exceeded. Rebuilt Entaneer `candidate_91` (104.48% soft accel, 55.68% hard speed, 0 hard violations, 0/111 Studio collisions, event 122.39/151.46 deg, MuJoCo 0 hits / 0 near / 0.00 s behind / 15.27 deg worst follow) and `candidate_full` (107.56% soft accel, 57.31% hard speed, 0 hard violations, 0/111 collisions, event 124.52/152.98 deg, MuJoCo 0 hits / 0 near / 0.00 s behind / 15.83 deg worst follow). Private receipts in `_out/rl-video-1203/voice-isolated/entaneer-over-accel-20261211/`.

## Done
- Read rules, shared memory, source README, prior handoff; isolated branch created.
- 2026-12-11: Implemented Nong Studio per-motion over-acceleration tick (soft rig limit vs hard servo spec, unknown hard accel stated explicitly, real-module user-present confirm, 4-lang Help, changelog, sabotage-proven `check_over_accel`) and rebuilt/validated Entaneer video-following candidates (`candidate_91` and `candidate_full`) with full-song MuJoCo replay.

## Next
Refined (user 2026-12-11): the tick is a real control in Nong Studio, per motion, where motions follow a video.
- SOFT limit = our configured/assumed rig limit: ticked motions may exceed it, no extra confirm.
- HARD limit = the servo's real speed/acceleration from its spec: stays blocked or warned on a real module, and
  playing above it needs the user present. If a spec value is unknown, say so; do not invent one.
- Edit Studio sources (parts), not built files; Help in th/en/zh/ja; change log; reuse existing helpers.
- Branches claude/mice-ids-1210 and claude/mice-keys-1210 rename strings in Studio files: keep this change small and
  in its own part file where possible.

User 2026-12-11 (replaces the acceleration-bounded candidate): follow the video even above the rig's acceleration limit.
- A per-motion tick "allow over-acceleration" (yes/no, stored with the motion, shown in the UI, Help in 4 languages).
  Set it to YES for the current motions (move 91 included). Without the tick the old limit still rejects.
- This is for simulation / Studio data only. Playing a ticked motion on a real module must need an explicit confirm
  each time (or be clamped), with the user present. Add a QC check proven by sabotage. Never move hardware.

- Do not retry variants of the same taper. Prepare a Studio-native, acceleration-bounded candidate at the same timeline; compare with the archive and validate any export end to end.
1. Voice transcription is complete. Reuse the archived device receipts and only retry NPU with a measured lower-memory path.
2. Review actual speech against the clip timestamps, create simulated FAQ items only from verified speech, and test incomplete/no-match answers.
3. Compare existing cached Come references and previously missed moves on common metrics. Train only after reference validation and resource coordination. Retain baselines and deliver checked projects through results/index.html, with simulation and motion constraints verified.
4. Verify real watcher/provider activity and lifecycle before the old watcher may be enabled.

## Blocked
- AI Watch was OFF. Starting main watcher 2026-12-03 02:41 read expired historical limits and started two unwanted old resumes; stopped watcher and our spawned jobs. Logs _out/ai_watch/events.log and logs/codex-12030241-*.log. One failed app runtime provisioning. Check no collateral changes. Watcher remains OFF; task on task/rl-video-1203, not main, so fallback task discovery may miss it. PR #329 has merged; this task now owns separate WIP changes in its worktree. Desktop rollout metadata cwd is E:/final_proj/mice (not repo); validate long-handoff discovery and actual desktop resume before relying on it.
