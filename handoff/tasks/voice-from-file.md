# Voice: add a voice from a sound file

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: project-thread-laptop
Lease-until: -
Status: doing
Waiting-for:
Updated: 2026-12-25 09:55 +0700
Branch: claude/voice-from-file-1225
Last commit: -
Plan: -

## Goal
User 2026-12-25 (thread "Make voice natural and playful"): give a sound file (mp3 or another format) of a voice the person is allowed to use, and use it as a voice on the Voice page.

## Requirements and decisions
- 2026-12-25, project thread: only voices with permission; no copying of Google's voice; the file stays on this PC, never in Git or the cloud; the default voice is not changed.

## Doing now
Plan (file: why; how it is checked):
- `apps/voice/voice_import.py`, `apps/voice/service.py`, `apps/voice/speaker.py`, `apps/voice/profiles.py`: check, cut and save a voice from a file; consent with owner and date; delete; `check_voice_import`.
- `apps/voice/app.js`, `apps/voice/index.template.html`, `apps/voice/style.css`, built `apps/voice/index.html`, `apps/voice/index.legacy.html`: the section on the Voice page.
- `apps/voice/lang/th.json`, `apps/voice/lang/ja.json`, `apps/voice/lang/zh.json`, `apps/voice/help/en.html`, `apps/voice/help/th.html`, `apps/voice/help/ja.html`, `apps/voice/help/zh.html`: four languages and Help.
- `main_python/hub_auth.py`, `main_python/main.py`: signed-in only, through the hub, and only from the PC that runs it (else `this_pc_only`); reason codes for too big; longer wait for the voice making.
- `apps/voice/tts_spark/speaker.py`: the temp copy of the joined recording is removed after use.
- Default character is never written (`default_character`), like every other save.
- One import step at a time uses its own lock in `service.py`, not `exclusivePaths`. `/import` holds the character lock only while it picks the folder: held for the whole import, one waiting switch would stop every question for minutes.
- Code review 2026-12-25 (gemini): five findings, all fixed: a far `service` address gets no voice file; the lock above; clipped parts are judged at the level of the file; the voice maker's temp copy stays in the waiting folder; a deleted event voice leaves the chosen one. Second round: copying a character skips the unsaved sound (`apps/voice/profiles.py`), fixed.
- `apps/voice/speaker.py`: a saved voice that is gone (deleted or switched off) is not chosen; the language's own voice speaks.
- `qc/checks/check_voice_user_clips.py`: its text check follows the new line that adds the own voice.
- `qc/checks/check_voice_import.py`: the check above, through the helper and through the hub.
- `docs/changelog/entries/2026-12-25-voice-from-file.md`, `docs/changelog/looks/voice-from-file-1225.json`, `docs/CHANGELOG.md`, `docs/systems/app-camera.md`, `docs/systems/app-voice.md`, `docs/systems/hub-apps.md`, `docs/systems/hub-auth.md`, `docs/systems/hub-show.md`, `docs/systems/hub-web.md`, `docs/systems/qc.md`, `docs/systems/studio.md`: records and maps.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/voice/voice_import.py` | see plan | done | changed QC | this branch |
| `apps/voice/service.py` | see plan | done | changed QC | this branch |
| `apps/voice/speaker.py` | see plan | done | changed QC | this branch |
| `apps/voice/profiles.py` | see plan | done | changed QC | this branch |
| `apps/voice/tts_spark/speaker.py` | see plan | done | changed QC | this branch |
| `apps/voice/app.js` | see plan | done | changed QC | this branch |
| `apps/voice/index.template.html` | see plan | done | changed QC | this branch |
| `apps/voice/style.css` | see plan | done | changed QC | this branch |
| `apps/voice/index.html` | see plan | done | changed QC | this branch |
| `apps/voice/index.legacy.html` | see plan | done | changed QC | this branch |
| `apps/voice/lang/th.json` | see plan | done | changed QC | this branch |
| `apps/voice/lang/ja.json` | see plan | done | changed QC | this branch |
| `apps/voice/lang/zh.json` | see plan | done | changed QC | this branch |
| `apps/voice/help/en.html` | see plan | done | changed QC | this branch |
| `apps/voice/help/th.html` | see plan | done | changed QC | this branch |
| `apps/voice/help/ja.html` | see plan | done | changed QC | this branch |
| `apps/voice/help/zh.html` | see plan | done | changed QC | this branch |
| `main_python/hub_auth.py` | see plan | done | changed QC | this branch |
| `main_python/main.py` | see plan | done | changed QC | this branch |
| `qc/checks/check_voice_import.py` | see plan | done | changed QC | this branch |
| `qc/checks/check_voice_user_clips.py` | see plan | done | changed QC | this branch |
| `docs/changelog/entries/2026-12-25-voice-from-file.md` | see plan | done | changed QC | this branch |
| `docs/changelog/looks/voice-from-file-1225.json` | see plan | done | changed QC | this branch |
| `docs/CHANGELOG.md` | see plan | done | changed QC | this branch |
| `docs/systems/app-camera.md` | see plan | done | changed QC | this branch |
| `docs/systems/app-voice.md` | see plan | done | changed QC | this branch |
| `docs/systems/hub-apps.md` | see plan | done | changed QC | this branch |
| `docs/systems/hub-show.md` | see plan | done | changed QC | this branch |
| `docs/systems/hub-auth.md` | see plan | done | changed QC | this branch |
| `docs/systems/hub-web.md` | see plan | done | changed QC | this branch |
| `docs/systems/qc.md` | see plan | done | changed QC | this branch |
| `docs/systems/studio.md` | see plan | done | changed QC | this branch |

## Next
1. PR 710: second code review, then ready and auto-merge.
2. After merge: Voice page check on this PC; a real voice file heard by a person is not done.

## Blocked
Nothing.

## Plan review
- Round 1, gemini: CHANGES
  - `default` character immutability is broken: [service.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/service.py) (`imports()`/`do_import()`) writes `_pending/`, `voice.json`, and deletes directly under `user_voice_folder()` without checking `profiles.active.lower() == "default"`, unlike [profiles.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/profiles.py) and `write_store()`.
  - Concurrent import race and missing character guard: `/import` is missing from `exclusivePaths` in [voice_profiles.json](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/config/voice_profiles.json), so `POST /import` holds `profile_lock.shared()` and concurrent `check` calls wipe each other's `_pending/` dir ([voice_import.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/voice_import.py)); `save` also checks no profile revision.
  - Temp audio leak contradicts deletion: [voice_import.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/voice_import.py) calls [speaker.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/tts_spark/speaker.py), whose `joined()` creates a `NamedTemporaryFile(suffix=".wav", delete=False)` that `main()` never unlinks, leaving a copy of the person's recording in OS temp after `delete()`.
  - Oversize and timeout errors lose their reason: [main.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/main_python/main.py) (`voice_proxy`) rejects `>64 MB` via `send_err()` (no `code` field) and times out at `180 s` (shorter than `300 s`/`600 s` in [voice_import.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/voice_import.py)), while [app.js](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/app.js) (`importCall`/`checkImport`) ignores `r.error`, checks no `file.size` client-side, and shows generic `"That did not work."`.
  - Local-PC claim does not hold over the hub: [en.html](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/help/en.html) (and th/ja/zh) says `"admin, on the robot's PC"`, but [main.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/main_python/main.py) proxies `/api/voice/import` for any signed-in LAN client and [service.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/service.py)'s loopback check only sees the hub (`127.0.0.1`); enforce `is_self` in `main.py` or align Help.
  - Missing tests in [check_voice_import.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/qc/checks/check_voice_import.py): no HTTP test through `VoiceHandler`/hub (`401`, signed-in check/preview/save/delete, `default` refusal, `Speaker.people()`/`say()` wiring), and missing `ffmpeg` returns early before testing pure-Python `save`/`delete`/`listing`/`people`.
- Round 2, gemini: CHANGES
  - Stale look receipt will fail `check_web_look`: [voice-from-file-1225.json](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/docs/changelog/looks/voice-from-file-1225.json) was taken at `03:47:56`, before Round 1 fixes edited [app.js](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/app.js) and rebuilt [index.html](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/index.html) (`file.size`, `this_pc_only`, `default_character`), so its `screens` digests are stale; re-run `web_look.py shoot` and `review`.
  - Character-switch UI bugs in [app.js](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/app.js): `loadStores()` keeps `this.voicesLoaded = true` (so `fillOneVoice()` skips `/api/voice/voices` and shows the previous character's imported voices) and never refreshes `#importList` or clears `#importReview`/`importId`; also `init()`'s `input` listener sets `this.profileDirty = true` on `#importName`/`#importOwner`/`#voiceFile` and `saveImport()` never resets it, blocking character switches.
  - Missing hub and `Speaker.say()` tests in [check_voice_import.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/qc/checks/check_voice_import.py): `over_http()` hits `VoiceHandler` directly and never starts the hub (`F.start_hub()`), leaving [main.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/main_python/main.py)'s new `403 this_pc_only`, `400 too_big`, and live `401` login gate untested, and still never tests `voices_by_lang()` or `say()` with an imported voice.
  - Hub errors without `code` still lose their reason: [app.js](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/app.js) (`importWhy(r.code)`) ignores `r.error`, turning hub `503` (helper off) and `504` (timeout) into `"That did not work."`, while [main.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/main_python/main.py) still hardcodes `"within three minutes"` on `504` despite setting `wait = 960` for `/api/voice/import`.
  - Deleting a currently selected imported voice breaks natural speech fallback: [service.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/service.py) leaves `"person:import-<id>"` in `voice.json`, and in [speaker.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-from-file/apps/voice/speaker.py) `person()` returns `None` (`natural = False`), causing Edge to refuse (`not one of its voices`) and falling back to flat Windows SAPI.

Plan decision: claude - round 2 findings were checked against the code and fixed: the box is reset and voices re-read on a character change, typing in the box no longer marks the character edited, hub errors keep their sentence, the 504 text gives the real wait, a gone saved voice falls back to the language voice, hub and fallback tests added (check_voice_import 35/0), look retaken. No third review round.
