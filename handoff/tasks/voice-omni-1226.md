# Robot voice: OmniVoice as the default voice, tunable on the Voice page

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
ETA: 2026-12-27 02:30-03:45
Tier: hard
Kind: project
Conversation:
Lease-until: 2026-12-27 02:37 +0700
Status: doing
Waiting-for:
Updated: 2026-12-27 01:52 +0700
Branch: claude/voice-omni-provider-1226
Last commit: deeebf87
Plan: -

## Goal
The robot's Thai voice sounds natural and answers fast, and the owner can tune it on the Voice page.

## Requirements and decisions
- 2026-12-26, user (project thread, voice notes): the fast samples sound more natural, make them the default and make it faster again.
- 2026-12-26, user: the split between เยี่ยมชม is wrong; make the voice a little less stiff; wants to adjust it without help.
- 2026-12-26, user: the drawn-out spellings come out broken, so they are dropped.
- 2026-12-26, coordinator: add OmniVoice as a voice provider, default, with automatic fallback when the model or free graphics memory is missing, without closing other programs; non-commercial licence (CC BY-NC), the user was told; weights and audio stay out of git.
- Open: how natural it sounds is judged by the user's ear; no person has listened to the new samples yet.

## Doing now
Deliver by PR, then rebuild and restart the Hub and the voice helper, set the voice in the active profile and check it live.
Files and how each is checked:
- apps/voice/ (page, app.js, help in four languages, lang strings, speaker.py, providers.py, spoken_form.py, tts_omni/): the voice checks, then the real page in a browser at 390, 768 and 1440 px with worst-case words.
- config/voice_people.json, config/voice_providers.json, config/voice_styles.json: check_voice_people and check_voice_styles.
- qc/checks/check_voice_people.py, qc/checks/check_voice_styles.py: run them.
- docs/ (change-log entry, experiment record, system map, look record): the gate checks.
- config/voice.json (first-start default), apps/voice/service.py and local_llm.py (rest a failed provider, close the helper on unload): check_voice_people.
How the round 1 findings are handled (each has a test in check_voice_people):
1. Fresh PC: config/voice.json now names the new voice and +20%; a profile that already chose a voice keeps it.
2. Old helper: /health gives a code stamp; a helper with another stamp is told to quit; unloading Voice closes it.
3. The provider is not offered as the one speaker of everything, and a saved choice of it is ignored in the shared order.
4. A take that stays without a voice or cut off is answered 422 and is not stored.
5. A full graphics card answers 503; Voice rests the provider and the next voice speaks.

## Handoff (2026-12-26, owner is moving to another computer)
Branch `claude/voice-omni-provider-1226`, PR 740 (draft, no auto-merge label).

Done: OmniVoice provider as default with fallback, tuning on the Voice page, Help in four languages, change log, experiment record. Code review round 3 (7 findings) fixed with tests. Picture review answered.

Left, in order:
1. Independent code re-review of the 7 fixes (Codex, or Gemini) until approved.
2. PR ready, add label `auto-merge`, watch GitHub CI until merged.
3. Provision the helper on the PC that runs the Hub (`apps/voice/tts_omni/README.md`): Python venv, model cache, reference clip and its text under `.local/tts_omni/`.
4. Rebuild MiceHub.exe, restart Hub and voice service, set the Thai voice to `person:nong` in the active profile, check one live line.
5. Follow-up: retake the Help illustration pictures; translate the older English labels on the Voice page.

NOT live yet: the running Hub and voice service still use main, and the active profile still names `person:thai-woman-3`.

Only on the old PC (not in git): the OmniVoice venv, model weights and reference clip (trial folder on the D: drive), listening samples under `.local/voice_samples/`, other voice models and recordings, voice profiles. Copy these before wiping it. The weights can be downloaded again; the recordings cannot.

How natural the voice sounds has not been judged by a person on the newest samples.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: e174c922

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/voice/app.js` | sound quality and word list on the page | modified | browser at 360/768/1440, voice checks | 0f007756 |
| `apps/voice/help/en.html` | two Help items | modified | voice checks | 706db284 |
| `apps/voice/help/ja.html` | two Help items | modified | voice checks | 706db284 |
| `apps/voice/help/th.html` | two Help items | modified | voice checks | fe1834d7 |
| `apps/voice/help/zh.html` | two Help items | modified | voice checks | 706db284 |
| `apps/voice/idle_unload.py` | count the helper as a held model | modified | check_voice_people | fe1834d7 |
| `apps/voice/index.html` | tiles and word list markup | modified | browser at 360/768/1440, voice checks | 0f007756 |
| `apps/voice/index.legacy.html` | tiles and word list markup | modified | browser at 360/768/1440, voice checks | 0f007756 |
| `apps/voice/index.template.html` | tiles and word list markup | modified | browser at 360/768/1440, voice checks | 66b5116a |
| `apps/voice/lang/ja.json` | 14 strings | modified | voice checks | 66b5116a |
| `apps/voice/lang/th.json` | 14 strings | modified | voice checks | 66b5116a |
| `apps/voice/lang/zh.json` | 14 strings | modified | voice checks | 66b5116a |
| `apps/voice/local_llm.py` | part of the new voice support | modified | voice checks | e33cfcb7 |
| `apps/voice/providers.py` | call to the OmniVoice helper | modified | voice checks, live helper test | 66b5116a |
| `apps/voice/service.py` | unload keeps the helper off; new default voice | modified | check_voice_people | fe1834d7 |
| `apps/voice/speaker.py` | order, stand-in, restart wait, word list | modified | voice checks, end-to-end run | deeebf87 |
| `apps/voice/spoken_form.py` | skip a broken word row | modified | check_voice_people | c011eb51 |
| `apps/voice/style.css` | word rows | modified | browser at 360/768/1440 | fe1834d7 |
| `apps/voice/tts_omni/README.md` | new helper | added | live: 8 lines, times in records | 66b5116a |
| `apps/voice/tts_omni/server.py` | new helper | added | live: 8 lines, times in records | 706db284 |
| `config/voice.json` | new default voice | modified | voice checks | e33cfcb7 |
| `config/voice_people.json` | voice, provider, faster speed | modified | voice checks | fe1834d7 |
| `config/voice_providers.json` | voice, provider, faster speed | modified | voice checks | 66b5116a |
| `config/voice_styles.json` | voice, provider, faster speed | modified | voice checks | 66b5116a |
| `docs/CHANGELOG.md` | record and change log | modified | read over | fe1834d7 |
| `docs/changelog/entries/2026-12-26-voice-omni.md` | record and change log | added | read over | fe1834d7 |
| `docs/changelog/looks/voice-omni-provider-1226.json` | picture review record | added | web_look status complete | 115eabe9 |
| `docs/experiments/experiment-records.md` | record and change log | modified | read over | 66b5116a |
| `docs/systems/app-voice.md` | system map entry | modified | system check | 68976d7d |
| `docs/systems/motion-smooth.md` | - | modified | not run | fe1d1be0 |
| `qc/checks/check_voice_first_sentence.py` | cover the new voice | modified | ran | e33cfcb7 |
| `qc/checks/check_voice_people.py` | cover the new voice | modified | ran | deeebf87 |
| `qc/checks/check_voice_pre_speak.py` | cover the new voice | modified | ran | e33cfcb7 |
| `qc/checks/check_voice_styles.py` | cover the new voice | modified | ran | 42461770 |
| `qc/checks/check_voice_tts.py` | - | modified | not run | deeebf87 |

## Plan review
- Round 1, codex: CHANGES
  - A fresh install still selects Premwadee at `+0%`. Setting one active profile leaves that default in place. Test first boot and preserve existing profiles’ explicit choices. [config/voice.json](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/config/voice.json:211)
  - Restarting Voice can reconnect to the old OmniVoice process on port 8780. The `/health` check accepts any `ok` response, and Voice shutdown leaves the child running. Verify the new process after deployment and cover GPU release on unload. [speaker.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/speaker.py:777) [service.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/service.py:1465)
  - The provider picker lets users save OmniVoice as the sole global speaker, but the backend requires an OmniVoice persona and Thai text. That choice can mute other replies. Exclude it from the global picker and test the saved configuration. [app.js](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/app.js:3673) [speaker.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/speaker.py:507)
  - If every take fails the audio checks, the helper still returns HTTP 200 and the caller can cache the faulty clip. Test exhausted retries and send unusable audio to the fallback path. [server.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/tts_omni/server.py:226) [speaker.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/speaker.py:1008)
  - The fallback test only simulates a helper that is unready. A ready helper that hits GPU OOM returns HTTP 500, which receives no cooldown and can fail again on every line. Test fallback and recovery after a warm helper fails. [check_voice_people.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/qc/checks/check_voice_people.py:179) [service.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/service.py:364)
- Round 2, codex: CHANGES
  - A take with an over-limit pause still returns HTTP 200 and can be cached. Test fallback when all four takes split a phrase like เยี่ยมชม. [server.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/tts_omni/server.py:242)
  - Idle unload misses OmniVoice when only its model is loaded, and the FAQ watcher can restart it after unload. Test that it stays off until speech is requested. [idle_unload.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/idle_unload.py:112) [service.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/service.py:1398)
  - The FAQ watcher and a live reply can both launch OmniVoice before either stores the process handle. Serialize startup and test that overlapping requests launch one helper. [speaker.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/speaker.py:803)
  - Switching pronunciation languages silently discards unsaved rows. Preserve drafts per language or prompt before clearing them, and test switching away and back. [app.js](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/app.js:3067)
  - OmniVoice checks helper readiness before reading its cache, so a warm clip can fall back to another voice while the helper starts. Check the cache first and test playback with the helper stopped. [speaker.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/speaker.py:530)
  - Rebuilding the Hub leaves the private runtime and reference clip to be provisioned separately. Verify the deployed checkout has both and that OmniVoice actually spoke the live test line. [README.md](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/tts_omni/README.md:7)
Plan decision: claude - all round 2 findings fixed with tests (a pause is closed up instead of refused, so the voice does not switch); the private runtime and reference clip are documented in the helper README and get verified with a live line at deploy.
