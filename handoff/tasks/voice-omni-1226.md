# Robot voice: OmniVoice as the default voice, tunable on the Voice page

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-26 14:28 +0700
Branch: claude/voice-omni-provider-1226
Last commit: c011eb51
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

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ecbd0bda

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/voice/app.js` | sound quality and word list on the page | modified | browser at 360/768/1440, voice checks | 66b5116a |
| `apps/voice/help/en.html` | two Help items | modified | voice checks | 66b5116a |
| `apps/voice/help/ja.html` | two Help items | modified | voice checks | 66b5116a |
| `apps/voice/help/th.html` | two Help items | modified | voice checks | 66b5116a |
| `apps/voice/help/zh.html` | two Help items | modified | voice checks | 66b5116a |
| `apps/voice/index.html` | tiles and word list markup | modified | browser at 360/768/1440, voice checks | 66b5116a |
| `apps/voice/index.legacy.html` | tiles and word list markup | modified | browser at 360/768/1440, voice checks | 66b5116a |
| `apps/voice/index.template.html` | tiles and word list markup | modified | browser at 360/768/1440, voice checks | 66b5116a |
| `apps/voice/lang/ja.json` | 14 strings | modified | voice checks | 66b5116a |
| `apps/voice/lang/th.json` | 14 strings | modified | voice checks | 66b5116a |
| `apps/voice/lang/zh.json` | 14 strings | modified | voice checks | 66b5116a |
| `apps/voice/providers.py` | call to the OmniVoice helper | modified | voice checks, live helper test | 66b5116a |
| `apps/voice/speaker.py` | order, stand-in, restart wait, word list | modified | voice checks, end-to-end run | 66b5116a |
| `apps/voice/spoken_form.py` | skip a broken word row | modified | check_voice_people | c011eb51 |
| `apps/voice/style.css` | word rows | modified | browser at 360/768/1440 | 66b5116a |
| `apps/voice/tts_omni/README.md` | new helper | added | live: 8 lines, times in records | 66b5116a |
| `apps/voice/tts_omni/server.py` | new helper | added | live: 8 lines, times in records | 66b5116a |
| `config/voice_people.json` | voice, provider, faster speed | modified | voice checks | 66b5116a |
| `config/voice_providers.json` | voice, provider, faster speed | modified | voice checks | 66b5116a |
| `config/voice_styles.json` | voice, provider, faster speed | modified | voice checks | 66b5116a |
| `docs/CHANGELOG.md` | record and change log | modified | read over | 66b5116a |
| `docs/changelog/entries/2026-12-26-voice-omni.md` | record and change log | added | read over | 66b5116a |
| `docs/experiments/experiment-records.md` | record and change log | modified | read over | 66b5116a |
| `qc/checks/check_voice_people.py` | cover the new voice | modified | ran | c011eb51 |
| `qc/checks/check_voice_styles.py` | cover the new voice | modified | ran | 66b5116a |

## Plan review
- Round 1, codex: CHANGES
  - A fresh install still selects Premwadee at `+0%`. Setting one active profile leaves that default in place. Test first boot and preserve existing profiles’ explicit choices. [config/voice.json](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/config/voice.json:211)
  - Restarting Voice can reconnect to the old OmniVoice process on port 8780. The `/health` check accepts any `ok` response, and Voice shutdown leaves the child running. Verify the new process after deployment and cover GPU release on unload. [speaker.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/speaker.py:777) [service.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/service.py:1465)
  - The provider picker lets users save OmniVoice as the sole global speaker, but the backend requires an OmniVoice persona and Thai text. That choice can mute other replies. Exclude it from the global picker and test the saved configuration. [app.js](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/app.js:3673) [speaker.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/speaker.py:507)
  - If every take fails the audio checks, the helper still returns HTTP 200 and the caller can cache the faulty clip. Test exhausted retries and send unusable audio to the fallback path. [server.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/tts_omni/server.py:226) [speaker.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/speaker.py:1008)
  - The fallback test only simulates a helper that is unready. A ready helper that hits GPU OOM returns HTTP 500, which receives no cooldown and can fail again on every line. Test fallback and recovery after a warm helper fails. [check_voice_people.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/qc/checks/check_voice_people.py:179) [service.py](/E:/final_proj/MICE/mice_system/.staging/voice-omni-1226/apps/voice/service.py:364)
