# Voice: more natural and playful

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 14:11 +0000
Branch: claude/project-thread-esv74f
Last commit: -
Plan: -

## Goal
User 2026-12-24 (thread "Make voice natural and playful"): the voice sounds unnatural; make it able to tease the person it talks to. How?

## Requirements and decisions
- Teasing uses call_as when known, never guesses a name, never about looks; the level is adjustable (coordinator, 2026-12-24). Levels = the existing manners polite / friendly / playful / sassy.
- Voice choice is the user's: samples first, then wire it in. Open: which sample.

## Doing now
User 2026-12-24 (later): "do it until it is finished". Coordinator: offer voices 3-6 for Thai without changing the default, then check Premwadee and the playful manner on the laptop.

## File status
| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `apps/voice/speaker.py` | `alsoSpeaks` voices listed; stand-in follows the line's language | done | QC --changed | this checkpoint |
| `apps/voice/app.js` | quick tiles show those voices | done | QC --changed; not seen in a browser with live list | this checkpoint |
| `config/voice_providers.json` | edge `alsoSpeaks.th` | done | QC --changed | this checkpoint |
| `qc/checks/check_voice_people.py` | check for the list | done | passed | this checkpoint |
| `docs/changelog/entries/2026-12-24-voice-many-lang-thai.md`, `docs/CHANGELOG.md` | entry | done | QC | this checkpoint |

## Facts found
- Thai voices: tts.voices.th in config/voice.json; the UI lists a voice by its name prefix (apps/voice/speaker.py voice_lang), so en-US *MultilingualNeural voices cannot be picked for Thai yet. edge-tts speaks Thai with them (tried 2026-12-24, cloud).
- From the cloud th-TH-PremwadeeNeural closed the connection on every try (about 7) while Niwat and multilingual voices answered. Not checked on the PC.
- Manner wording reaches model answers only, not saved answers (answerer.py `_think_prompt`).

## Next
1. Laptop: Premwadee check, playful manner with the local model, voices 3-6 on the Voice page.
2. On the PC: hear the playful manner with the local model, check the teasing is polite; hear the samples on the robot speaker.

## Blocked
- Nothing; the voice choice is the user's.
