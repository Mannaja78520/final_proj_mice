# Show who is using each camera on click

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Priority: urgent
Queue-reason: repair_pr
Late: missed 2026-12-29 14:50: Backend viewer tracking already committed at e82078ace8e1; finishing UI, QC, web_look and PR (was left: Implement viewer tracking, clickable Camera UI, 4-lang strings, QC and PR) / missed 2026-12-31 19:20: code and viewer check are done; only verification remains (was left: Frontend viewer details UI, watch.html who=window, 4-lang + Help, QC check, changelog, web_look, PR) / missed 2027-01-01 00:55: plan review round 2 found real points that needed fixes (was left: changed QC, web_look, independent review, PR) / missed 2027-01-01 03:15: code and changed QC done; review not started yet (was left: QC, commit, independent review of the diff, PR)
Queue: auto
Tier: architect
ETA: unknown
Left: Verify GitHub quick-qc and full-qc on main-merge head, then AI Watch independent draft review, ready, and auto-merge
ETA-why: Main conflict with 42fe4fab resolved and local changed QC passed 2044/0; GitHub CI and AI Watch review timing are external
Kind: project
Conversation: auto-20270101062434
Lease-until:
Status: doing
Waiting-for:
Updated: 2027-01-01 06:44 +0700
Branch: gemini/camera-viewer-details
Last commit: e0cfef2b
Plan: -

## Goal
In the MICE Cameras page (`apps/camera/`), make the `In use right now: <N>` indicator clickable so the user can see which clients/features are currently using that camera (e.g. Cameras page live view, Separate window, Face recognition, Virtual camera, Photobooth, Web browser, Other program).

## Requirements and decisions
- 2026-12-29 (user chat): Clicking `In use right now: N` (`ใช้งานอยู่ตอนนี้: N`) on a camera card must show what/which clients are currently using that camera.
- Design decision (2026-12-29): Keep `join()`/`leave()` backward-compatible with zero-arg callers (`token = relay.join(who=..., detail=...)`, `relay.leave(token=None)`). Expose `viewerList` inside existing `GET /api/cameras` rows so no extra polling endpoint is needed; opening the panel refreshes `/api/cameras` once for live accuracy.
- Scope decision (2026-12-29): Keep changes strictly within `apps/camera/` (plus QC/docs/changelog) so `check_one_app_per_pr` stays green; identify face recognition via `stream=face` / `FaceStreamChannel` without needing to modify `apps/faces/`.
- 2027-01-01 (managed task brief): Keep PR 783 drafted with `auto-merge`. AI Watch owns independent approval and the ready transition. Plan review below supersedes the original Camera-only scope for the watcher tag and Hub privacy filter.

## Doing now
2027-01-01 (Gemini, architect): Merged `origin/main` (`42fe4fab`) taking `main`'s `docs/PLAN.html` and `docs/plan_state.js`, rebuilt `docs/CHANGELOG.md`, re-drafted PR 783 (`auto-merge` kept), verified local focused + changed QC green, and pushing for GitHub CI and AI Watch draft review.

## Previous checkpoints
- 01:39 user pause at `2078c9b8` stopped QC while it waited for the lock, and review before results. 04:35 Claude resumed 0 behind origin/main and committed `docs/systems/qc.md` (643 → 644 paths).
- 04:35 changed QC first run 2000/1: `check_faces_sight_log` could not find the JPG because E: temp had 1.54 GB free; `SightLog` suppresses images below 5 GB. Switched drives: focused check passes 48/0 on C: (38 GB free), fails on E:. Changed QC with C: temp passed 2042/0 in 73.1s. Disk/test cleanup is separate work.
- CI run `53043587116` at `0408f78e` flagged undefined `--fg` (Linux 2 and 5), duplicated shared `Face recognition` and reserved Home `Photobooth` (Linux 1), and escalation (Linux 4). Repaired CSS token, shared and contextual labels, escalation record, and rebuilt HTML before the prior green checkpoint.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 42fe4fab

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/camera/app.js` | Viewer panel and contextual Photobooth label | modified | Fake-media browser at 390/1280 px | 043562fe |
| `apps/camera/cam_relay.py` | PC and face viewer lifetimes | modified | check_cam_viewers and check_camera_viewers | f20d9395 |
| `apps/camera/cam_sources.py` | Return viewer types and ages | modified | check_cam_viewers and check_camera_viewers | c9817ac2 |
| `apps/camera/cam_stream.py` | Classify streams and release disconnected viewers | modified | check_cam_viewers and check_camera_viewers | c9817ac2 |
| `apps/camera/cam_web.py` | Browser relay viewer lifetimes | modified | check_cam_viewers and check_camera_viewers | 3f0361fc |
| `apps/camera/help/en.html` | Viewer instructions and known limit | modified | Help capture, check_ui_needs_lang | c9817ac2 |
| `apps/camera/help/ja.html` | Viewer instructions and known limit | modified | Help capture, check_ui_needs_lang | c9817ac2 |
| `apps/camera/help/th.html` | Viewer instructions and known limit | modified | Help capture, check_ui_needs_lang | c9817ac2 |
| `apps/camera/help/zh.html` | Viewer instructions and known limit | modified | Help capture, check_ui_needs_lang | c9817ac2 |
| `apps/camera/index.html` | Rebuilt Camera page | modified | Fake-media browser at 390/1280 px, package archive | 043562fe |
| `apps/camera/lang/ja.json` | Translate viewer labels and reuse shared face label | modified | Fake-media browser at 390/1280 px, check_language | 043562fe |
| `apps/camera/lang/th.json` | Translate viewer labels and reuse shared face label | modified | Fake-media browser at 390/1280 px, check_language | 043562fe |
| `apps/camera/lang/zh.json` | Translate viewer labels and reuse shared face label | modified | Fake-media browser at 390/1280 px, check_language | 043562fe |
| `apps/camera/style.css` | Viewer panel layout and themed text color | modified | Fake-media browser at 390/1280 px, check_css_tokens | 043562fe |
| `apps/camera/virtual_cam.py` | Track virtual camera as a viewer | modified | check_cam_viewers and check_camera_viewers | f20d9395 |
| `apps/camera/watch.html` | Tag separate-window streams | modified | Browser capture and check_cam_viewers and check_camera_viewers | 9e15e6aa |
| `apps/faces/look.py` | Tag face watcher requests | modified | check_friend_api | c9817ac2 |
| `docs/CHANGELOG.md` | Generate the user-facing changelog | modified | check_changelog | 9e15e6aa |
| `docs/changelog/entries/2026-12-31-camera-viewer-details.md` | Feature and browser evidence | added | Changelog build and browser | 70d5c8ca |
| `docs/changelog/looks/camera-viewer-details.json` | Refreshed visual evidence | added | 16 pictures and Gemini review | 043562fe |
| `docs/systems/app-camera.md` | Camera check coverage | modified | check_systems | 9e15e6aa |
| `docs/systems/hub-media.md` | Hub camera check coverage | modified | check_systems | 9e15e6aa |
| `docs/systems/qc.md` | Generated check count | modified | check_systems | 87dafd8c |
| `main_python/hub_api_cameras.py` | Gate client details by session permission | modified | check_cam_viewers and check_camera_viewers, packaged | f20d9395 |
| `promt.md` | - | modified | not run | uncommitted |
| `qc/checks/check_cam_viewers.py` | Verify stream connect and disconnect | modified | check_cam_viewers | c9817ac2 |
| `qc/checks/check_camera_viewers.py` | Verify viewer types, sessions, and the CameraApp panel behavior | added | Node 24 passed; 7/7 deliberate regressions caught, original source restored, changed QC green | 36f58bac |
| `qc/checks/check_friend_api.py` | Verify face watcher stream tags | modified | check_friend_api | c9817ac2 |

## Facts found
- Camera tracks token lifetimes for PC, browser and face-relay viewers; `viewerList` travels with `viewers` on `/api/cameras`. Other programs that bypass Hub cannot be identified there. Hub gates viewer addresses by session permission.
- Slow-refresh demo at 390/1440 px showed the hidden address reservation prevents the late panel shift. Earlier header and camera grid shifts on initial load were outside this change.

## Done
- Feature, four-language Help and fake-camera coverage are in draft PR 783. Browser verification of the CI repair passed all four languages at 390 and 1280 px, with theme color, escaped details, Escape and empty state checked. Zero console errors or overflow. Captured 16 images of the Camera page states, separate window, and Help; inspected the open list at each width. Wait log `wait_for_c7ag1f5e.log`.
- Gemini visual review flagged the idle watch image and raw Help fragment presentation, including older Help wording. Compared the affected lines with origin/main and verified that Hub Help supplies styling and image paths. All eight findings have evidence in the visual record; `web_look.py status` is complete. Idle watch display and older Help wording are follow-ups.
- PyInstaller completed in 81.1s using a private C: output. Package is 90,444,487 bytes, SHA-256 `714F6AD3F3BD00F78278367CC33AB4A9ED6322286B068012B5486F3634A89393`. Verified the archive includes the Hub camera API and byte-identical Camera HTML and three language assets. `pyi-archive_viewer` was absent from PATH; PyInstaller's archive API succeeded with the module's actual top-level name. Build log `wait_for_44b9ul98.log`. No live installation or real camera access.
- Original GitHub CSS, language, ways-in and escalation checks are locally green. Focused run before staging was 205/1 in 52.4s: `check_web_look` compares the new on-disk record against committed `HEAD` by design. Commit unchanged screen files and their matching visual record together, then rerun the gate on that commit.
- First changed QC on `043562fe` was 2037/4 in 86.2s. Three stale assertions expected the old Photobooth key and required the shared face label in each app pack. Updated the test to check the same shared-plus-app packs the browser uses, with the contextual Photobooth key. The fourth required the literal `console errors 0` proof wording; updated the changelog to match. Browser artifacts match the committed screen files.
- Gemini's diagnostic retry had headless file permission denied. Claude verified language overlay, contextual key, proof regex and the committed visual gate from excerpts. Its missing-label concern is covered by the explicit Camera translations and successful four-language browser assertions. Preserved the test's fallback for a null strings value. This was diagnostic advice; AI Watch still owns the independent PR review.
- Local QC at `47435186` with C: temp: `--changed --quiet` 2042/0 in 81.0s (`wait_for_o_wt0327.log`); focused CSS, language, ways-in, escalation and visual gates 206/0 in 51.7s (`wait_for_v7bfha03.log`, incidental shutdown message with exit 0); initial viewer, relay and privacy checks 793/0 in 79.1s (`wait_for_lk5zl21s.log`).
- 04:50 Codex renewal recorded the actual cross-provider takeover, preserving all failed tries. Gemini hard advisor confirmed the E:/C: diagnosis and the missing escalation record at GitHub head `0408f78e` (quick-qc 614/1, `check_escalate`). This narrow consult is separate from independent PR review.
- The missed-ETA advisor could not open the brief. This worker read it and reconciled its stale implementation item with the branch diff, full handoff and live CI. The remaining work is verification and merge.
- GitHub `quick-qc` (`53050605269`) and `full-qc` (`53050605292`, all 11 jobs) passed on `36f58bac`, and AI Watch marked PR 783 ready at 05:56 before PR 784 (`42fe4fab`) merged to `main` at 06:24 and conflicted on `docs/PLAN.html` / `docs/plan_state.js`. Merged `42fe4fab` taking `main`'s plan state, rebuilt `docs/CHANGELOG.md`, and re-drafted PR 783 (`auto-merge` retained). Focused gates passed 624/0 in 82.7s (`wait_for_tmyj_wlq.log`); first `--changed` run failed 2002/1 in 81.8s (`wait_for_x2yjec7e.log`) because `TMPDIR` pointed to `E:` (<5 GB free for `check_faces_sight_log`); with `TMPDIR` on `C:` (37.29 GB free), `check_faces_sight_log` passed 48/0 in 8.6s and `--changed --quiet` passed 2044/0 in 83.9s (`wait_for_horaufrh.log`).

## Next
1. Verify GitHub `quick-qc` and `full-qc` on the pushed `origin/main` merge commit and repair any new failure. App and test source are unchanged from green `36f58bac`.
2. Keep PR 783 draft with `auto-merge`. On worker exit AI Watch enters its merge tracking phase, runs independent review, marks ready upon approval, and verifies squash merge.

## Blocked
- Draft approval and merge are pending. Real cameras and face recognition hardware remain untested.

## Tried
- Tried 2026-12-31 18:57:25 codex (normal): a code change - failed: still red: check_camera_viewers
- Stronger 2027-01-01 00:19:02 codex (hard): codex answered as advisor, model gpt-6.3-astra
- Tried 2027-01-01 00:48:47 claude (hard): a code change - failed: still red: check_web_look
- Tried 2027-01-01 04:36:43 claude (architect): a code change - failed: still red: check_faces_sight_log
- Stronger 2027-01-01 04:50:13 codex (architect): codex works on it now, model gpt-6.2-sol, effort high
- Tried 2027-01-01 05:09:16 codex (architect): Focused web gate before committing the refreshed screenshots and screen source - failed: check_web_look compares against HEAD; worktree proof was newer than HEAD; local run 205/1
- Tried 2027-01-01 05:09:17 codex (architect): Changed QC after the Camera theme and language fixes - failed: 2037/4; test required app-only translation for a shared key and old Photobooth label, and web proof parser requires console errors 0
- Stronger 2027-01-01 05:11:26 claude (hard): Verified shared-plus-app translation contract and contextual key, committed screenshot gate, and console-errors-0 proof format. Browser evidence resolves concern about absent Camera labels; preserve null dictionary fallback.
- Tried 2027-01-01 05:39:25 codex (architect): Consolidated prior task evidence and ran changed QC - failed: 2043/1 at 81.6s, check_one_app_per_pr lost the standalone cross-app reason and Part of marker
- Tried 2027-01-01 05:39:27 codex (architect): Restored only Cross-app reason and reran changed QC - failed: 2043/1 at 84.0s, check_one_app_per_pr still requires a batch label or Part of marker resolving to an existing task
- Stronger 2027-01-01 05:40:43 claude (architect): claude answered as advisor, model opus

## Plan review
- Round 1, codex: CHANGES
  - `config/faces.json:56` disables the face stream by default. `apps/faces/look.py:50–55,128–138` sends untagged requests, so recognition appears as “Other program.” Tag both paths with `who=faces`.
  - `cam_sources.py:419` reads count and list separately. A concurrent join or leave can make them disagree. Derive both from one snapshot.
  - `app.js:358–373` displays cached viewer addresses before refresh and retains them on failure, potentially exposing them after session expiry. Clear details until authorization succeeds.
  - `check_camera_viewers.py:113–116` checks privacy through source strings only. Test actual guest and authenticated responses, plus the default face-recognition request.
  - The plan omits `main_python/hub_api_cameras.py`, which already contains the privacy change. Include it in ownership and verification.
- Round 2, codex: CHANGES
  - The face service can already own a webcam through its direct relay. That path sends no HTTP request, and the Cameras list only reads relays in its own process, so it can show zero during face recognition. [look.py](/E:/final_proj/MICE/_wt/mice-camera-viewers/apps/faces/look.py:153) · [cam_sources.py](/E:/final_proj/MICE/_wt/mice-camera-viewers/apps/camera/cam_sources.py:357)
  - Closing and reopening the panel starts another refresh. The older response can arrive last and overwrite the newer roster. Ignore superseded responses and test that order. [app.js](/E:/final_proj/MICE/_wt/mice-camera-viewers/apps/camera/app.js:349)
  - Photobooth detection covers port 8131, which belongs to APOE. The standard booth uses 8121 and falls through to generic classification when it sends that referrer. Cover both configured booths in the test. [cam_stream.py](/E:/final_proj/MICE/_wt/mice-camera-viewers/apps/camera/cam_stream.py:47) · [partners.json](/E:/final_proj/MICE/_wt/mice-camera-viewers/config/partners.json:86)
  - The new QC check never opens and disconnects a real stream request. Extend the existing fake-camera test to verify `/api/cameras` shows the tagged viewer during the stream and removes it after disconnect. [check_camera_viewers.py](/E:/final_proj/MICE/_wt/mice-camera-viewers/qc/checks/check_camera_viewers.py:99) · [check_cam_viewers.py](/E:/final_proj/MICE/_wt/mice-camera-viewers/qc/checks/check_cam_viewers.py:105)
  - The Camera and Faces changes need a `Cross-app reason:` plus a batch label or an existing parent reference to pass the merge check. Add that requirement to the plan. [check_one_app_per_pr.py](/E:/final_proj/MICE/_wt/mice-camera-viewers/qc/checks/check_one_app_per_pr.py:21)

Plan decision: claude - go ahead: all round 1 and round 2 points are fixed in code or tests; the one left (a program that opens the camera itself, without the Hub) is stated in Help in 4 languages and in the PR. The diff still gets a fresh review before auto-merge.

## Plan review answers (claude, 2027-01-01)
- Round 1: `apps/faces/look.py` adds `who=faces` on both paths, `cam_sources.py` takes one count/list snapshot, `app.js` hides details until refresh succeeds, and `check_camera_viewers.py` exercises real guest/login responses and the default face request. Scope includes `main_python/hub_api_cameras.py`, `apps/faces/look.py` and `qc/checks/check_friend_api.py` so both apps agree on the watcher identity.
- Round 2: Help in four languages and the PR explain that direct camera owners do not send anything to the Hub. `app.js` accepts the newest panel refresh, `cam_stream.py` handles both booths (8121, 8131), and `check_cam_viewers.py` checks the roster during a fake-camera stream. Real cameras were untested. The idle `watch.html` empty image icon and English control names in Thai Help predate this branch.

Cross-app reason: the face watcher in Faces must name itself so the Cameras list in Camera can show it; one without the other shows the wrong name.
Part of `camera-viewer-details`.

## Review findings
By gemini, 2027-01-01 05:26 +0700. Fix each one, or write here why it is wrong.

[qc/checks/check_camera_viewers.py:150](file:///E:/final_proj/MICE/_wt/mice-camera-viewers/qc/checks/check_camera_viewers.py#L150-L166): Frontend viewer behavior is only checked with static substring matches, leaving click-refresh, superseded out-of-order `/api/cameras` responses (required by Plan review round 2 and claimed as "refresh" in File status), pending/error address hiding, HTML escaping, and Escape-to-close completely unverified by QC; add a Node fake-DOM test of `CameraApp` (following `qc/checks/check_camera_need_login.py`) that exercises opening/refreshing `.viewer-toggle`, resolving an older fetch after a newer one without overwriting the newer roster, keeping `v.detail` pending/hidden on fetch failure, escaping HTML in `v.detail`, and closing on Escape.

VERDICT: CHANGES

2027-01-01 (Codex): Fixed with a Node harness driving the real CameraApp click and key handlers on a fake card with deferred `/api/cameras` responses. `tools/sabotage.py` caught 7/7 regressions (wrong refresh URL, out-of-order overwrite, exposure while waiting or on HTTP 401, raw HTML, missing Escape behavior, and a visible pending style), then restored both app files and passed (`wait_for_nu4ak7oa.log`). The first invocation passed empty JSON through `wait_for.py` and ran no tests or mutations (`wait_for_2ji43yhf.log`); recovered with a temporary JSON file. Previous full-qc at `e4d3383c`, Linux 4, failed on the handoff's 153 lines (3171/1). Consolidated historical evidence to meet the 150-line gate.
- QC logged the six deliberate app.js regressions as failed implementation tries from 05:32:39 to 05:33:48. The sabotage log preserves them as expected failures. Changed QC returned 2043/1 in 81.6s and 84.0s (`wait_for_aa2s7yms.log`, `wait_for_6jzj6uox.log`) because consolidation removed both cross-app markers; restoring only the reason was insufficient. Running `allowed()` against the handoff with and without its original `Part of` line reproduced the pass/failure. Claude confirmed both markers resolve in local and CI checkouts (`wait_for_lrl4rf6_.log`).
- Final verification with C: temp and Node 24: viewer, handoff, cross-app and escalation checks 329/0 in 50.0s (`wait_for_5mygwmiy.log`); changed QC 2044/0 in 80.6s (`wait_for_0dtph5no.log`). No hardware or new packaged build was needed for the test-only change.
