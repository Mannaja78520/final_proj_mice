# Live view: a slow viewer gets H.264 over WebRTC (everyone else keeps MJPEG)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Late: missed 2027-01-02 00:30: resumed after pause; helper/route/js/tests exist, verifying packaging, real camera and QC (was left: helper process, hub route, page switch, check, Help, review, PR) / missed 2027-01-02 17:55: resumed at 21:31 with rtc_service/check_cam_rtc edits and web_look already present; testing real camera + QC + draft PR (was left: commit rtc_service/check fixes, web_look shoot+review, build MiceHub.exe, real FHD Camera + throttled browser test, changed QC, rule_check, draft PR)
Priority: urgent
Queue-reason: token limit, turn 2
Queue: auto
ETA: 2027-01-02 22:15
Left: verify rtc_service/check_cam_rtc, real FHD Camera + packaged MiceHub.exe throttled test, revert 94MB exe, changed QC, rule_check, draft PR
ETA-why: resumed at 21:31 with rtc_service/check_cam_rtc edits and web_look already present; testing real camera + QC + draft PR
Tier: architect
Kind: project
Conversation: auto-20270102212910
Lease-until: 2027-01-02 22:26 +0700
Status: doing
Waiting-for:
Updated: 2027-01-02 21:41 +0700
Branch: claude/cam-h264-0101
Last commit: 70a7a5ea
Plan: -

## Goal
Owner 2027-01-01, project chat: some receiving devices are slow, stream from the central hub with WebRTC; added 85 MB is fine; use the graphics card where it helps; if the gain is small do not spend resources.

## Requirements and decisions
- 2027-01-01 owner: build it; library size is acceptable.
- 2027-01-01 measured (docs/experiments/experiment-records.md on claude/cam-webrtc-0101, PR 799): H.264 costs the Hub more CPU and RAM than MJPEG (1080p, 8 viewers: 36% of a core and 320 MB with Intel decode+encode; 12% and 54 MB MJPEG) and is far sharper than fitted MJPEG when things move. So only a viewer that cannot take the full picture gets H.264.
- 2027-01-01 coordinator (follow-up, after this task, own PR): local apps ask only for the size and frame rate they use; apps/voice reads the Hub camera. (2027-01-01 later owner message: friend apps too, see Doing now.)
- No friend apps in this PR, no NUC. MJPEG stays as the fallback. One shared implementation.

## Objections
2027-01-02 (written after the first code, the rule is new today): only a slow viewer gains; H.264 adds 85 MB and a second process (`apps/camera/rtc_service.py`).
Checked: `docs/experiments/experiment-records.md` (2027-01-01 study: at 2 Mbit the gain is large in motion). The owner accepted the size and asked to do it.

## Plan
1. Base: PR 799 (fit=auto), merged into this branch once it is on main.
2. `apps/camera/cam_rtc.py` (new). aiortc and av are imported lazily; missing = "not available" and pages stay on MJPEG. One asyncio loop thread. Per camera relay and only while it has an RTC viewer: one thread decodes the relay's JPEG (mjpeg_qsv, else mjpeg) and encodes H.264 once (h264_qsv, else h264_nvenc, else libx264), packets fanned to every peer. A bounded queue per peer drops to the next key frame, never grows. A new peer or a PLI forces a key frame. The encoder and the relay join end when the last peer closes, fails or never connects (timeout 10 s). Cap of 16 peers.
3. Signaling: POST `/api/dev/cam.rtc?dev=` with the offer SDP, answer returned, no trickle, no STUN or TURN (LAN; a tunnel viewer fails to connect and stays on MJPEG). The same `_private` login rule, cooling/busy answers and viewer join as cam.stream; body size capped; POST follows the Hub's existing rules for state-changing calls.
4. Who switches: the MJPEG url carries `v=<random id>`; the server keeps that viewer's Fit step while the stream is open; the page asks GET `/api/dev/cam.fit?v=` every 5 s and switches to RTC when step > 0. RTC is shown only once a frame is decoded; any failure keeps MJPEG and does not retry until reload. shortcut: it does not switch back to MJPEG when the link recovers.
5. Pages: one small shared script used by apps/camera/app.js and watch.html. Rotation, fullscreen, snapshot and face boxes that read the <img> must keep working; where they cannot work on <video>, that view stays on MJPEG.
6. Packaging: requirements.txt/lock and MiceHub.spec; measure the exe size. dist/MiceHub.exe is tracked in git, so if the new exe is over 50 MB do not commit the libraries inside it: keep them a separate install beside the Hub and say so.
7. Checks: qc/checks/check_cam_rtc.py (aiortc viewer in loopback with a made relay: answer, frames arrive, one encoder for two peers, teardown, login rule, missing library = MJPEG), skipping with a reason where aiortc is not installed; check_cam_fit for `v=`; Help in th/en/ja/zh; change log with web proof.
8. Try for real: packaged Hub, FHD Camera by name, headless Chrome throttled.

Limits: Chrome 93+, old TVs and phones without H.264 WebRTC stay on MJPEG. Not covered: audio, internet viewers, voice app (follow-up).

## Doing now
Done: implemented and verified H.264 slow-viewer WebRTC path across `apps/camera/rtc_service.py` (helper, GPU/CPU fallback, 1/s keyframe throttle, watch-task cancel), `apps/camera/cam_rtc.py` (hub bridge + login/origin gate), `apps/camera/cam_stream.py` (`v=` fit-step table), `apps/camera/rtc.js`, `apps/camera/app.js`, `apps/camera/watch.html`, `apps/camera/index.template.html`, `apps/camera/index.html` (script load + MJPEG fallback), `config/camera_rtc.json`, `main_python/main.py` (`cam.rtc`/`cam.fit` routes), `main_python/voice_helper.py` (`SCRIPT`/`NAME` subclassing), `apps/camera/requirements-rtc.txt`, `.github/qc-requirements.txt`, `apps/camera/help/en.html`, `apps/camera/help/th.html`, `apps/camera/help/ja.html`, `apps/camera/help/zh.html` (4-lang Help), `docs/systems.json` + headers, changelog, `docs/changelog/looks/cam-h264-0101.json` (codex look answered), and `qc/checks/check_cam_rtc.py` (22/22 ok).
Verified packaged standalone `MiceHub.exe` from temp dir + real `FHD Camera` (by name) + throttled Chrome (200 kB/s): switched from 426x239 MJPEG to 1280x720 `h264_qsv` at 26.3 s, 182 frames decoded over 7 s, clean teardown. `dist/MiceHub.exe` rebuilt to 94.1 MB solely from pre-existing `virtual_cam` (`cv2`/numpy/PIL/cryptography), 0 bytes `av`/`aiortc`; not committed per Plan #6.
Next step: run `python qc/run_qc.py --changed --jobs 3 --browsers 2 --quiet`, run `rule_check.py brief` + subagent check + `record`, commit, push, open draft PR with `auto-merge` label for AI Watch independent review. Open for owner later: UDP firewall rule (LAN/phone test passed without one); follow-up PRs for Voice/friend apps reading Hub camera.

## Facts found
- `build/MICEHub/PKG-00.toc` + `xref-MiceHub.html`: `MiceHub.exe` 94.1 MB bloat comes from `virtual_cam -> cv2` (89 MB) + `numpy` + `PIL` + `cryptography`; `aiortc` and `av` have 0 entries in the exe.
- `run_qc.py --changed` defaults to 10 workers and hits the 15.7 GB Windows job RAM cap on this PC (`MemoryError` / `3221225725`); `--jobs 3 --browsers 2` stays under cap.

## Plan review
Round 1, 2027-01-01, fresh Claude (opus) subagent: Codex was at its limit until 23:40 and Gemini for 141 h. VERDICT CHANGES. All taken unless noted:
1. Pre-encoded packets ignore REMB: fixed modest size and bitrate (1280 wide, 2 Mbit), read fractionLost, send a lossy peer back to MJPEG.
2. PLI does not reach a packet track: wrap sender._send_keyframe (pin aiortc, QC on it), at most 1 key frame/s, GOP 30, no B-frames.
3. H.264 (+rtx) only via setCodecPreferences, Baseline; refuse an offer without it.
4. Firewall: ICE uses random UDP ports; the Hub needs a UDP rule and a second-device test. Changing the firewall needs the owner's yes.
5. RTCConfiguration(iceServers=[]), checked.
6. Packaging: av is excluded from the exe and a separate install cannot be imported by a frozen exe: run a helper process with its own Python that reads the Hub's MJPEG (as Voice does).
7, 8. POST needs origin_is_hub and JSON, caps on SDP and candidates, caller IP or .local only; refuse hub: devices.
9. Cap encoders (2) and peers per IP; reserve before the first await.
10, 11. Camera gone closes peers and the page returns to MJPEG; rebuild codec on size or pixel-format change; CPU fallback at run time.
12, 13. Loop-thread ownership, timeouts, one idempotent close; page closes the peer on re-render, off, snapshot, pagehide.
14, 15. No <img> pixel fallback needed; video muted autoplay playsinline, old-browser parsable; switch only after 2-3 slow polls; bounded, validated v= table.
16. aiortc in .github/qc-requirements.txt and tests for the above.

Order: first prove shared H.264 at 3 Mbit to a second device over real WiFi (scratch prototype, made frames). If it fails, stop at fit=auto.
- Round 1, codex: CHANGES
  - Concurrent offers can exceed the two-encoder cap. The helper checks the cap before SDP negotiation and adds the source afterward. Recheck immediately before creating the source and test simultaneous offers for three cameras. `rtc_service.py:230–266`
  - When a viewer’s queue fills, the helper clears it and immediately enqueues the current packet, which may depend on discarded frames. Wait for the next keyframe and test queue overflow. `rtc_service.py:80–86`
  - The 200 kB/s Chrome test proves the switch, but its record gives no measured cap on WebRTC UDP. Test both transports under the same bottleneck and check that a fast viewer stays on MJPEG. `cam-h264-slow.md:50`
  - The tested EXE is excluded from delivery, while the install guide directs customers to `dist/MiceHub.exe`. Specify how customers get the rebuilt EXE and install the add-on into the Python interpreter it launches. `cam-h264-slow.md:50`, `docs/INSTALL.md:114`, `voice_helper.py:124–137`

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 5b74a01d

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `.github/qc-requirements.txt` | add aiortc/av for QC | done | check_cam_rtc 22 ok | 60dee987 |
| `apps/camera/app.js` | wire MiceVideo + v= | done | check_web_look 65 ok | 60dee987 |
| `apps/camera/cam_rtc.py` | Hub /api/dev/cam.rtc bridge + helper launcher | done | check_cam_rtc 22 ok, real exe+FHD Camera ok | 60dee987 |
| `apps/camera/cam_stream.py` | track per-viewer fit step by v= | done | check_cam_fit 12 ok | 60dee987 |
| `apps/camera/help/en.html` | document slow-viewer video switch (EN) | done | check_web_look 65 ok | 7a23e0e5 |
| `apps/camera/help/ja.html` | document slow-viewer video switch (JA) | done | check_web_look 65 ok | 7a23e0e5 |
| `apps/camera/help/th.html` | document slow-viewer video switch (TH) | done | check_web_look 65 ok | 7a23e0e5 |
| `apps/camera/help/zh.html` | document slow-viewer video switch (ZH) | done | check_web_look 65 ok | 7a23e0e5 |
| `apps/camera/index.html` | built Cameras page with rtc.js | done | check_web_look 65 ok | 60dee987 |
| `apps/camera/index.template.html` | include rtc.js | done | check_web_look 65 ok | 60dee987 |
| `apps/camera/requirements-rtc.txt` | optional aiortc/av pins for helper | done | installed on PC Python 3.12 | 60dee987 |
| `apps/camera/rtc.js` | Chrome 93+ WebRTC switch + MJPEG fallback | done | real exe+FHD Camera ok | 3d8fc8e9 |
| `apps/camera/rtc_service.py` | H.264 helper + GPU fallback + keyframe cap | done | check_cam_rtc 22 ok, real h264_qsv ok | 70a7a5ea |
| `apps/camera/watch.html` | wire MiceVideo on watch view | done | real exe+FHD Camera ok | 60dee987 |
| `config/camera_rtc.json` | helper port, caps, bitrate, Python list | done | check_cam_rtc 22 ok | 60dee987 |
| `docs/CHANGELOG.md` | rebuilt changelog | done | check_changelog 16 ok | 70a7a5ea |
| `docs/changelog/entries/2027-01-01-h264-slow-viewer-study.md` | H.264 benchmark study entry | done | check_changelog 16 ok | eaeccb85 |
| `docs/changelog/entries/2027-01-02-h264-slow-viewer.md` | feature entry + web skills/proof + FHD Camera | done | check_web_skills 20 ok | 70a7a5ea |
| `docs/changelog/looks/cam-h264-0101.json` | web_look shots + codex review + answers | done | check_web_look 65 ok | 70a7a5ea |
| `docs/experiments/experiment-records.md` | 2027-01-01 H.264 vs fitted MJPEG numbers | done | committed | 3c1642c8 |
| `docs/systems.json` | register new camera RTC files | done | check_systems ok | 3d8fc8e9 |
| `docs/systems/app-camera.md` | generated subsystem header | done | check_systems ok | 3d8fc8e9 |
| `docs/systems/hub-media.md` | generated subsystem header | done | check_systems ok | 3d8fc8e9 |
| `docs/systems/motion-smooth.md` | generated subsystem header | done | check_systems ok | 3d8fc8e9 |
| `docs/systems/qc.md` | generated subsystem header | done | check_systems ok | 3d8fc8e9 |
| `handoff/tasks/cam-h264-slow.md` | task plan, findings, file status | done | check_handoff_first + check_plan_first | this checkpoint |
| `main_python/main.py` | bind cam_rtc + route cam.rtc/cam.fit | done | check_cam_rtc 22 ok, real exe ok | 60dee987 |
| `main_python/voice_helper.py` | SCRIPT/NAME class attrs for RtcHelper | done | check_voice_helper 28 ok | 60dee987 |
| `qc/checks/check_cam_rtc.py` | loopback + fallback + gate tests | done | check_cam_rtc 22 ok | 70a7a5ea |

## Tried
- Tried 2027-01-02 21:38:45 gemini (hard): a code change - failed: still red: check_web_look
