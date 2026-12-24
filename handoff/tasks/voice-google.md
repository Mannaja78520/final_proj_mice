# Google AI Studio voices (optional)
Owner: claude
Status: paused (usage limit)
Branch: claude/voice-google-1225 (stacked on claude/voice-from-file-1225 -> claude/voice-persona-1225)

## Done (commit is WIP, compiles, pages built, never run against a server)
apps/voice/google_voice.py, providers.py request shape, speaker.py, service.py /google, hub_auth GATED, UI card, lang th/ja/zh, help 4 langs.

## Next
1. qc/checks/check_voice_google.py with a fake server (names stripped, live off, kept lines, no stand-in voice, defaults off).
2. tools/systems.py build + docs/systems.json ownership; changelog entry; web_look proof; run_qc --changed.
3. Order to land: PR 703, then persona, then from-file, then this. PR 694 still to confirm merged.
4. Regenerate voice samples; add F5-TTS numbers and licence to experiment records.
