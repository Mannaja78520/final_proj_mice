# Voice: optional Google AI Studio voices

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 06:56 +0700
Branch: claude/voice-google-1225
Last commit: 37352a74
Plan: -

## Goal
The owner can easily use a Google AI Studio voice, live or with lines made ahead, on the Voice page.

## Requirements and decisions
- 2026-12-25, project thread: optional only, default voice unchanged; easy setup on the Voice page.
- 2026-12-25: live speaking and sending a registered person's name are admin switches, off by default; a free key gets no names ("คุณพี่"); only text is sent.
- 2026-12-25: never switch voice in the middle of a conversation, also when the network drops.
- 2026-12-25: keys stay on this PC, never in git or logs; the owner creates the key; a stand-in server until a key exists.

## Doing now
Plan (file: why; how it is checked):
- `apps/voice/google_voice.py`: new; settings, name removal before sending, lines made ahead; `check_voice_google` with a stand-in server.
- `apps/voice/speaker.py`, `apps/voice/providers.py`, `apps/voice/service.py`, `apps/voice/answerer.py`, `apps/voice/face_link.py`: use it; live speaking and names are off until the admin turns them on; no voice change in the middle of a conversation.
- `main_python/hub_auth.py`: `/api/voice/google` needs sign-in.
- `apps/faces/rules.py`, `main_python/hub_speak.py`: a greeting says whose name its words carry, so the helper can take it out; `check_voice_google` runs `decide()` and `/say` with no name seen before.
- `apps/voice/app.js`, `apps/voice/index.template.html`, `apps/voice/style.css`, built `apps/voice/index.html`, `apps/voice/index.legacy.html`: the Google card; the played sound is freed after use.
- `apps/voice/lang/th.json`, `apps/voice/lang/ja.json`, `apps/voice/lang/zh.json`, `apps/voice/help/en.html`, `apps/voice/help/th.html`, `apps/voice/help/ja.html`, `apps/voice/help/zh.html`: four languages and Help.
- `qc/checks/check_voice_google.py`, `qc/checks/check_voice_styles.py`: the checks.
- `docs/changelog/entries/2026-12-25-voice-google.md`, `docs/changelog/looks/voice-google-1225.json`, `docs/CHANGELOG.md`, `docs/systems/app-voice.md`, `docs/systems/qc.md`: records and maps.

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| apps/voice/google_voice.py | new: settings, name removal, lines made ahead | done | check_voice_google 27/0 | 37352a74 |
| apps/voice/speaker.py, providers.py, service.py, answerer.py, face_link.py | use it; request shape per Google docs | done | check_voice_google, check_voice_styles 55/0 | 37352a74 |
| main_python/hub_auth.py | /api/voice/google needs sign-in | done | check_hub_auth passed (changed QC) | 37352a74 |
| apps/faces/rules.py, main_python/hub_speak.py | pass the greeting's name to the voice helper | done | check_voice_google | this commit |
| apps/voice UI, lang, help, built pages | Google card; page findings fixed | done | web_look 2 rounds, phone view checked | this commit |
| qc/checks/check_voice_google.py, check_voice_styles.py | stand-in test; live switch on in the old test | done | pass | this commit |
| docs/changelog entry, this file | records | done | changed QC | this commit |

## Facts found
- Google speech API (docs read 2026-12-25): POST /v1beta/interactions; Thai only on the newest speech model; free-tier text may be used to improve Google products; API terms forbid apps likely used by people under 18.

## Done
- Code, UI, 4-language help; stand-in test passes.

## Next
Push, pull request, GitHub full QC, merge. After merge: restart the voice helper on the PC; the owner adds their own API key on the Voice page.

2026-12-25 local `--changed` QC: 4923 passed; the stale system map was rebuilt; `check_voice_pre_speak` times out on this PC under load, and does the same on unchanged origin/main code.

## Blocked
- A real Google key (owner) for the live proof only.

## Plan review
- Round 1, claude: CHANGES
  - 1. **Name leak, short names:** `google_voice.remember()` stores the full name ("Somchai Jaidee"), but `format_multi_person` (`answerer.py:52-56`) speaks only the first word. `strip_names` looks for the full name, so "คุณSomchai" goes to Google on a free key. This happens with a full `person` in `/ask`, or a `callAs` of two words. Fix: also remember `short_person_name(n)`. The test misses this because `NAME` has no space.
  - 2. **Name leak, Hub greetings:** `apps/faces/rules.py:215` posts the greeting to `/api/speak`, then `hub_speak.py:415` sends plain text to `/say`. No name is passed, and `_names` is only in memory. After a helper restart, or before any face lookup in the helper, the name goes to Google when live is on. Fix: pass the names with the line. Test a fresh process with `_names` empty.
  - 3. **Made-ahead answers stay silent for recognised visitors:** `_ask` (`service.py:954`) adds the name to a saved answer, and `strip_names` turns it into "คุณพี่ครับ …". `lines_to_make` (`answerer.py:316-321`) makes only the plain answer, so the kept file is not found. With live off (the default), nothing is spoken. Fix: also make the "คุณพี่" form, or speak the plain answer. Test `/ask` with a person, then `/say`.
  - 4. **Google save breaks the next normal save:** `do_google` "save" rewrites `voice.json`, which changes `profiles.revision()`, but `google_view()` returns no revision and `app.js:3569` updates only `cfg.google`. The next `postConfig` gets 409 "This character changed elsewhere", also after Listen or Make. Fix: return `profile_state()` and set `profileRevision`. The save also skips `profiles.check`, so an old tab can overwrite another character's Google settings. `_http` runs without profiles, so it misses both.
  - 5. **"One talk, one voice" is not held for a saved `person:` voice:** `speak_order` puts the feeling service first, so the `order[:1]` cut at `speaker.py:482` does not apply. If the feeling service is down, the line can fall through Google to Edge or Windows. Fix: use `google_voice.chosen(self)` for the cut, and add a test.
  - (a fresh chat of the writer's own AI: no other one was free)
- Round 2, claude: CHANGES
  - Round 1's five fixes are in the code, but `## Plan review` has no answers to them. These problems remain:
  - 1. **Recognised visitors still get silence with live off.** `lines_to_make` (`answerer.py:311-341`) skips three forms that `/say` looks up: teasing lines with "คุณพี่" (`who = [""]` when names are off); saved answers for two or more people ("คุณพี่ และคุณพี่ครับ …"); saved answers with the real name when names and paid are on. Face greetings (`apps/faces/rules.py:187`) are never made ahead either. Fix: when no kept file matches, play the plain kept answer, and make the greetings ahead. Test each form through `/ask`, then `/say`.
  - 2. **`strip_names` damages normal words.** `google_voice.py:76-83` replaces any name of 2 or more letters, anywhere, ignoring case: "Ann" turns "annual" into "คุณพี่ual", and "นา" breaks "นาที". `_names` only grows until restart, so one visitor spoils later lines for everyone, and those lines then miss their kept file. Fix: pass each line's own names, and use word edges for Latin names. The test uses only one long name.
  - 3. **"One talk, one voice" is broken in the browser.** `deviceVoice` (`app.js:1513-1526`) does not check for Google. With Google first, "local" as backup and no speaking manner set, the browser's voice speaks when `/say` takes over 650 ms or fails (`app.js:1573-1609`). Fix: return null when `chain[0]` is "gemini", and add a page test.
  - 4. **Switching character while lines are being made mixes the two.** The `Preparing` thread calls `b.say` with no profile lock, while `profiles.bind` swaps `cfg_path` and `cache_dir`. The rest of character A's lines are then made with B's voice, into B's folder, using up the key's allowance. Fix: stop the job on a switch, and test it.
  - 5. **The plan misses changed files and a privacy test.** `apps/faces/rules.py` and `main_python/hub_speak.py` now carry `person`, but neither is in the plan or the file table. No check covers `decide()` → `/api/speak` → `/say` with `_names` empty, so that name leak could return unseen.
  - (a fresh chat of the writer's own AI: no other one was free)

Answers (claude, 2026-12-25). Round 1: all five fixed in commit 2918ec6e. Round 2:
1. With Google first and live off, replies and teasing lines now leave the name out, so made lines fit. Face greetings with a name stay text only; the settings card and Help say so.
2. Latin names match whole words; a short Thai name matches only after a form of address or at a word end. The list of seen names stays: removing more is the safe side.
3. `deviceVoice` returns null when Google is first.
4. Making lines stops when the character changes.
5. Plan and file table now name both files; tests cover `decide()` and `/say`.

Plan decision: claude - both rounds' findings are fixed and tested as answered above; the two review rounds are used up, so the independent code review checks the result.
