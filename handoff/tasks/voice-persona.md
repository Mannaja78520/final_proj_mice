# Voice: น้อง MICE persona, gestures, quicker try buttons

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation: project-thread-laptop
Lease-until: -
Status: doing
Waiting-for:
Updated: 2026-12-25 09:00 +0700
Branch: claude/voice-persona-1225
Last commit: -
Plan: -

## Goal
User 2026-12-24/25 (thread "Make voice natural and playful"): น้อง MICE speaks like a real young sibling in spoken Thai, moves with its playful lines, the slow ▶ buttons answer at once, and wrong words can be fixed.

## Requirements and decisions
- 2026-12-25, project thread: one synthetic voice for every line; no recorded clips. Gestures are data only; no real robot movement in testing. Default voice and manner unchanged.

## Doing now
Plan (file: why; how it is checked):
- `config/voice_teasing.json`, `config/voice_styles.json`, `apps/voice/teasing.py`, `apps/voice/speaker.py`: one self-word per voice gender, a gesture per topic; `check_voice_teasing`.
- `apps/voice/service.py`, `apps/voice/app.js`, `main_python/gestures.py`, `main_python/hub_api_studio.py`: a prepared line carries its gesture to the gesture player; `check_voice_teasing`, `check_voice_gestures`.
- `apps/voice/app.js`, `apps/voice/style.css`, built `apps/voice/index.html`, `apps/voice/index.legacy.html`: ▶ shows … at once, common samples are made ahead; real pictures with `tools/web_look.py`.
- `config/voice_say.json`, `apps/voice/spoken_form.py`: "written, said" pairs; `check_voice_teasing`.
- `apps/voice/tts_spark/server.py`: cap sound length and retry a runaway take; `check_voice_tail`.
- `apps/voice/help/en.html`, `apps/voice/help/th.html`, `apps/voice/help/ja.html`, `apps/voice/help/zh.html`: four-language Help.
- `qc/checks/check_voice_tail.py`, `qc/checks/check_voice_teasing.py`: the checks above.
- `qc/checks/check_voice_stt.py`, `qc/checks/check_faces_presence.py`: wait up to 120 s for the voice helper to start (15 s / 30 s failed on a busy PC).
- `docs/experiments/experiment-records.md`, `docs/changelog/entries/2026-12-25-voice-persona.md`, `docs/changelog/looks/voice-persona-1225.json`, `docs/CHANGELOG.md`, `docs/systems.json`, `docs/systems/app-voice.md`: records.
- `handoff/tasks/voice-own-recording.md`: waiting task for the owner's own recording.


## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `apps/voice/app.js` | see plan | done | changed QC | this branch |
| `apps/voice/help/en.html` | see plan | done | changed QC | this branch |
| `apps/voice/help/ja.html` | see plan | done | changed QC | this branch |
| `apps/voice/help/th.html` | see plan | done | changed QC | this branch |
| `apps/voice/help/zh.html` | see plan | done | changed QC | this branch |
| `apps/voice/index.html` | see plan | done | changed QC | this branch |
| `apps/voice/index.legacy.html` | see plan | done | changed QC | this branch |
| `apps/voice/service.py` | see plan | done | changed QC | this branch |
| `apps/voice/speaker.py` | see plan | done | changed QC | this branch |
| `apps/voice/spoken_form.py` | see plan | done | changed QC | this branch |
| `apps/voice/style.css` | see plan | done | changed QC | this branch |
| `apps/voice/teasing.py` | see plan | done | changed QC | this branch |
| `apps/voice/tts_spark/server.py` | see plan | done | changed QC | this branch |
| `config/voice_say.json` | see plan | done | changed QC | this branch |
| `config/voice_styles.json` | see plan | done | changed QC | this branch |
| `config/voice_teasing.json` | see plan | done | changed QC | this branch |
| `docs/CHANGELOG.md` | see plan | done | changed QC | this branch |
| `docs/changelog/entries/2026-12-25-voice-persona.md` | see plan | done | changed QC | this branch |
| `docs/changelog/looks/voice-persona-1225.json` | see plan | done | changed QC | this branch |
| `docs/experiments/experiment-records.md` | see plan | done | changed QC | this branch |
| `docs/systems.json` | see plan | done | changed QC | this branch |
| `docs/systems/app-voice.md` | see plan | done | changed QC | this branch |
| `handoff/tasks/voice-own-recording.md` | see plan | done | changed QC | this branch |
| `handoff/tasks/voice-persona.md` | see plan | done | changed QC | this branch |
| `main_python/gestures.py` | see plan | done | changed QC | this branch |
| `main_python/hub_api_studio.py` | see plan | done | changed QC | this branch |
| `qc/checks/check_voice_tail.py` | see plan | done | changed QC | this branch |
| `qc/checks/check_voice_teasing.py` | see plan | done | changed QC | this branch |
| `qc/checks/check_voice_stt.py` | longer helper start wait | done | changed QC | this branch |
| `qc/checks/check_faces_presence.py` | longer helper start wait | done | changed QC | this branch |

## Next
1. QC --changed green, push, PR with auto-merge.
2. A person listens to the samples.

## Blocked
- nothing

## Plan review
- Round 1, gemini: CHANGES
  - `warmQuick()` in [app.js](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/apps/voice/app.js#L2855-L2945) fires up to 11 `POST /api/voice/say` calls on every page load (even on the Talk tab and before login, where `/api/voice/say` is gated 401 in [hub_auth.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/main_python/hub_auth.py#L139)): warming all 6 `person:*` voices puts `feeling` first and spawns `tts_spark/server.py` on the GPU ([speaker.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/apps/voice/speaker.py#L670-L725)) even when Edge is chosen.
  - `do_say()` in [service.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/apps/voice/service.py#L1126-L1150) always calls `brain.say(..., prebuild=False)`, so `warmQuick()` bypasses `"prebuild": false` on quota-limited TTS providers (Gemini in [voice_providers.json](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/config/voice_providers.json#L102)), overwrites `_style_done`/`_heard`, and resets `idle_unload`; simpler/safer: warm only on the Voice tab when logged in, skip cold-starting `feeling`, and pass `prebuild: true` to `/say`.
  - Double-clicking `.try-it` in [app.js](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/apps/voice/app.js#L2833-L2838) breaks its `…` busy state: the first `speak()` returns early (`this.sayNow !== own`) and runs `done()`, resetting the button back to `▶` (`aria-busy="false"`) while the second request is still loading.
  - `style_choice()` in [speaker.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/apps/voice/speaker.py#L649-L660) only fills shipped `answer` when `"answer" not in entry`, so any existing character snapshot whose `playful` already had `"answer": {"wording": ...}` silently misses the new `lines` and `pronounByGender` fields.
  - Missing tests for the gesture chain and `spoken_form` wiring: [check_voice_teasing.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/qc/checks/check_voice_teasing.py), [check_voice_gestures.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/qc/checks/check_voice_gestures.py), and [check_gestures.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/qc/checks/check_gestures.py) never test `service.py` emitting `gesture`, `app.js` forwarding it, `gestures.plan(first=...)`, `voice_teasing.json` gesture IDs existing in [gestures.json](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/config/gestures.json), `Brain.say` calling `spoken_form`, or `.try-it` / `warmQuick`.
  - [voice-persona-1225.json](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/docs/changelog/looks/voice-persona-1225.json) never captured `.try-it` or its `…` state (the demo hub returns 503 with no voice helper, so `#settings` stays hidden and `querySelector('.try-it')` is `null` in `p2`), contradicting [2026-12-25-voice-persona.md](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/docs/changelog/entries/2026-12-25-voice-persona.md); [voice-persona.md](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/handoff/tasks/voice-persona.md#L31-L34) also collapses `## File status` to one summary row instead of one row per changed file.

### Answers to plan review round 1 (claude, 2026-12-25)
- Samples made on every page load: fixed. Made only once the tone tiles are on screen, with `prebuild: true`.
- Second click on a busy try button: fixed (ignored).
- Older character copy with its own `answer` keys: fixed (missing keys come from the shipped one).
- Gesture and spoken-word wiring had no check: added to `check_voice_teasing`.
- Try button never pictured: pictured with a stand-in list (no voice helper on the demo hub).
- One row per file in File status: fixed.
- Round 2, gemini: CHANGES
  - Round 1's `warmQuick` fix (`IntersectionObserver` + `prebuild: true`) still cold-starts `tts_spark/server.py` on the GPU whenever the Voice tab is opened: [app.js](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/apps/voice/app.js#L2950) still warms all 6 `person:*` voices, [voice_providers.json](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/config/voice_providers.json#L77-L94) has no `"prebuild": false` on `feeling`, and [speaker.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/apps/voice/speaker.py#L499-L501) still calls `feeling_ready()` under `prebuild=True` (spawning the server while falling back to Edge, so the feeling cache is not warmed); skip spawning `feeling` during `prebuild` or warm `v.own` only when `this.styleUp` is already true.
  - [warmQuick](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/apps/voice/app.js#L2874-L2884) still fires all 11 sequential `POST /api/voice/say` calls when a logged-out visitor opens the Voice tab, causing 11 `401` errors ([hub_auth.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/main_python/hub_auth.py#L139)); abort the warm queue on `401` (or check login first), and stop `prebuild: true` `/say` requests from counting against `idle_unload` in [service.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/apps/voice/service.py#L725-L734).
  - The checks added to [check_voice_teasing.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/qc/checks/check_voice_teasing.py#L65-L80) are source-text substring greps (even checking `'"%s"' % move` against raw `gestures.json` text instead of `registry.load(...)["gestures"]`), leaving `gestures.plan(first=...)` ([gestures.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/main_python/gestures.py#L293-L295), which also calls `variant(first)` twice), [hub_api_studio.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/main_python/hub_api_studio.py#L121), `Brain.say` applying `spoken_form`, `do_say` forwarding `prebuild=True`, `_ask` returning `gesture`, and `doGestures(..., gesture)` in [check_voice_gestures.py](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/qc/checks/check_voice_gestures.py) completely unexecuted by tests.
  - [style_choice()](file:///E:/final_proj/MICE/mice_system/.staging/voice-persona/apps/voice/speaker.py#L658-L668) re-reads and parses `config/voice_styles.json` from disk uncached on every call (even when `self.styles_path` is already the shipped file); skip when already on the shipped file or cache it by mtime like `self.styles()`.

### Answers to plan review round 2 (claude, 2026-12-25)
- Own voices warmed while their program is off: fixed (only while running).
- 401 repeated when logged out: fixed (the queue stops).
- Warm requests counting for idle unload: not changed. They happen only while a person is on the Voice tab, which is use.
- Checks were text greps: the gesture plan is now run for real and gesture ids are read as data. The page wiring stays text checks; the page itself was pictured.
- voice_styles.json read per line: not changed. A small local file, once per spoken line.

Plan decision: claude - go ahead; round 2 points fixed except idle unload and the file read, for the reasons above.
