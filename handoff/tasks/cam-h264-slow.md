# Live view: a slow viewer gets H.264 over WebRTC (everyone else keeps MJPEG)

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude:cam-h264
Tier: hard
Kind: project
Conversation:
Lease-until: 2027-01-02 01:36 +0700
Status: doing
Waiting-for:
Updated: 2027-01-01 21:36 +0700
Branch: claude/cam-h264-0101
Last commit: cfa538763
Plan: -

## Goal
Owner 2027-01-01, project chat: some receiving devices are slow, stream from the central hub with WebRTC; added 85 MB is fine; use the graphics card where it helps; if the gain is small do not spend resources.

## Requirements and decisions
- 2027-01-01 owner: build it; library size is acceptable.
- 2027-01-01 measured (docs/experiments/experiment-records.md on claude/cam-webrtc-0101, PR 799): H.264 costs the Hub more CPU and RAM than MJPEG (1080p, 8 viewers: 36% of a core and 320 MB with Intel decode+encode; 12% and 54 MB MJPEG) and is far sharper than fitted MJPEG when things move. So only a viewer that cannot take the full picture gets H.264.
- 2027-01-01 coordinator (follow-up, after this task, own PR): local apps ask only for the size and frame rate they use; apps/voice reads the Hub camera. Friend apps stay untouched.
- No friend apps, no NUC. MJPEG stays as the fallback. One shared implementation.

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
Plan review by another AI, then cam_rtc.py and its check.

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
