# app-voice

The voice helper: speech in (faster-whisper), answers (saved Q&A, then a local
model), speech out.

## Rules and traps

- Think wait per PC (`think_speed.py`, config `thinkWait`): a service is given up only after
  as long as the next in line is expected to take here; an unmeasured backup on the same PC
  counts as slow (NUC 2026-12-01: fixed 20 s switched to a 105-340 s HF answer). `check_voice_think_wait`.
- Built-in-GPU-only PC: `tools/ollama_backend.py` runs Ollama on the CPU until one background
  bench says the iGPU is faster; choice + reason in `.local/ollama_backend.log`. Ollama 0.34 needs
  OLLAMA_IGPU_ENABLE=1 for an iGPU and ignores CUDA_VISIBLE_DEVICES (use OLLAMA_LLM_LIBRARY=cpu).
  `check_ollama_igpu_choice`.
- Thai hearing on an Intel iGPU/NPU (`ov_whisper.py`, config `stt_openvino.json`): used only
  when `tools/stt_ov_bench.py` measured THIS PC's candidate as accurate as the CPU path on both
  similarity and exact clips, and faster. Export pinned to the ct2 source revision (today's HF
  main reads 0.51-0.59). Any OpenVINO error = CPU reload. `check_stt_openvino`.

- Conversation caps speech at 30 s after onset, waits up to 10 s for speech,
  and uses 1.5 s of elapsed quiet to finish a turn. It is turn-taking; it
  waits for its own reply and the rig to finish before reopening the mic.
- Fast device voice is a visible Voice setting (`tts.fastDeviceVoice`). A
  cached server reply wins first; after 650 ms an installed same-language
  voice may start. Named/scenario/mixed voice choices stay with the helper.
  Both playback and Stop own their callbacks; 650 ms is not audible latency.
- Local hearing batches ten-second windows (`local.hear` batchSize and
  chunkSeconds). Specialist pipelines are reused and released with models;
  a lazy CUDA failure replaces the actual specialist on CPU.
- A saved answer's `wholeQuestion` switch limits short social replies to
  whole questions, so an incidental greeting cannot trigger a greeting move.

- Settings are DATA in `config/voice.json`. The unsure-language second pass is
  `stt.fallback` (language, when_not_in, min_probability); no key, no pass.
- An empty store language means DETECT: no language and no bias prompt
  (`check_voice_stt`).
- The HELPER picks the voice (scenario, one voice, two-language line, then the
  map). The page sends a voice only for Try (`check_voice_source`).
- edge-tts options go as `--rate=-10%`: a split `-10%` is read as an option and
  the flat backup voice speaks. A backup wav is never cached under a neural
  voice's name (`check_voice_sound`).
- Answers are a sheet (A42-1): cells edited in place, one Save. Settings must
  not wait for `/api/modules/all` (10 s on a cold scan).
- Questions per language (A42-2): the sheet splits ONE `questions` list by
  script (service.py `detect_lang`, mirrored as `VoiceApp.askLang`) and joins
  it back on edit; the store shape does not change.
- The backup voice is never silent (A42-2): `/health` `voice` says natural
  or not and why; the page shows `#voiceWarn` (`check_voice_sound`).
- Who is there comes from the face watcher's live feed. Watcher down = their
  history, 2.5 s a look (PC, 2026-10-15): `/face` says `watcher:false` and the
  page POSTs `/api/faces/start?only=watcher` once (A42-4).
- `face.on` false (the page's Use faces) = no lookup, presence fails open,
  /camera and /identify refuse; missing = on (`check_voice_view`).
- Show the camera (A42-2): this device = getUserMedia shown only; a rig
  camera = `/api/dev/cam.stream?dev=` from faces.json `look.cameras`; it stops
  with the switch and a hidden tab, and never posts a frame (`check_voice_view`).
- Nothing picked = the "pc:" station the hub shares (`camPicked`), so the page
  never takes the PC webcam from the face app (user 2026-10-15). The picture
  shows only with Show the camera ticked, even while Check by itself reads it.
- Who does each job (A45-1): `use.hear/think/speak` in voice.json is an
  ordered list of ids from `config/voice_providers.json`; the first that
  works answers, a 429 or dead line rests it `restSeconds`. A new service in
  a known wire shape (providers.py WIRES) is one registry entry
  (`check_voice_services`).
- Keys never go in voice.json (GET /config is open on the WiFi, the repo is
  public): `main_python/voice_keys.json`, git-ignored and in SKIP_FILES;
  an old `googleApiKey` is moved there at start. POST /api/voice/keys is gated.
- Every answering service gets the local model's prompt (nearest saved
  answers, scenario, name) and the same guards; a reply in the wrong
  language goes to the next in line.
- Edge speaks in-process (`_edge_speak`), not `python -m edge_tts` per line.
- A scenario's `language` is the main language for that event: the unsure
  hearing pass, the voice fallback and fixed-language asks follow it.
- A45-24: `config/voice_intents.json` (read by `apps/voice/intents.py`) holds
  reply-language requests, read-aloud, new-verse, loanwords and the mixed
  Thai-English second hearing. Write `{3,4000}`, never `{3,}`: the JSONC
  loader drops a comma before `}` (`check_voice_intents`).
- The second hearing runs only when no saved answer fits AND part of the clip
  sounds English (`_language_share`): asked for English, whisper translates.
- A45-25: speaking manner = `config/voice_styles.json`; what a service can do
  is its speak job's `styles` (instruct / prosody / none). The manner is part
  of the cache name; the page's device voice is off while one is chosen
  (`check_voice_styles`). Gemini's manner is untested until a key exists.
- The feeling voice (`apps/voice/tts_spark/server.py`, provider `feeling`)
  runs in its OWN venv in `code/.local/tts_spark` (never under apps/: served
  with no login), transformers 4.57 vs 5.x here; started
  by the helper on first use; `prefer` in voice_styles puts it first. Its
  decode is one captured CUDA graph: HF generate was 50 ms/token on Windows.
  Tests stub `feeling_ready`: a real server on 8779 must not leak into QC.
- A45-26 (2026-10-22): every feeling clip gets a quiet lead + 450 ms tail (the
  last word was cut by the speaker); knobs are the speak job's `tune`, part of
  the cache name (`check_voice_tail`). Clarity first: `prefer` is empty, so
  Edge at -10% speaks (2.9% letters wrong vs 6.1% feeling at its best); a
  manner may still `prefer` the feeling voice. Each scenario has a `style`.
- A45-29: saved voices of the feeling voice (`config/voice_people.json`,
  "person:<id>", 32 invented speaker tokens, same-gender Edge `backup`); the
  speed reaches it as a tempo; the Thai ending/self-word follows the voice's
  gender (`agree`), a manner's own wins. Voice tab quick tiles: `featured`
  tones, `speeds`, women/men voices per language; a click saves
  (`check_voice_people`). `featured`/`speeds` fall back to the shipped
  voice_styles when a character's snapshot predates them.
- `compose` is a registry job with `sameAs: think`; a new verse is checked
  for shape (lines, length, script, list, greeting, saved answer), not rhyme.

- A45-27: named characters live under the voice store's `voice_profiles/` folder
  (location and allowed assets in `config/voice_profiles.json`). The first use
  snapshots existing settings, manners and answers into `default`, then starts
  an editable `current` copy. Main stores and default never receive character saves.
  Each folder has `voice.json`, `qa_data.json`, `voice_styles.json`, `gestures.json`, `audio/`, `motions/`.
- Selection persists in local `active.json`; config and manner edits on disk reload
  on the next request. API saves carry a content revision so stale tabs cannot
  overwrite a new character or external edits. Switching and requests share a lock;
  the audio warm-up uses its own settings snapshot and character cache directory.
- Recorded answer audio travels through `/say` and the single rig speech queue.
  Character YAML moves use the existing hub parser through POST `/api/seqsteps`;
  only `/api/play` moves a robot. Profiles are private, ignored by Git, promotion,
  build stamping and executable packaging.

- A55-1 (2026-10-29, PC): the "hanging" Voice app was a helper nobody started.
  `main_python/voice_helper.py` (VOICE_HELPER in main.py) owns its process:
  one start at a time, output to `.local/voice/helper.log`, Python from
  `config/voice_helper.json` (never the WindowsApps stub). The proxy, rig
  speech and Studio gestures start it on "connection refused"; a GET answers
  503 `starting`, a POST waits `waitSeconds`. QC sets MICE_VOICE_AUTOSTART=0
  (`check_voice_helper`).
- A55-2: `startSeconds` limits the startup message, never the child's
  ownership. Keep an alive child after that deadline; report the timeout
  instead of spawning another. Late health can recover; only an exited
  child may be replaced. The fake-clock regression covers the exact
  deadline, repeated/concurrent requests and recovery after real exit.
- Extensible languages: `detect_lang`, `scripts_in`, `answers_in`, `Brain.supported_langs`, `translate_all`, and `VoiceApp.answerKeys()` read configured languages from `config/voice.json` (`tts.voices` / `stt.languages`) and detect Hangul (`ko`), Cyrillic (`ru`), Arabic (`ar`), Devanagari (`hi`), and accented Latin scripts alongside `th`/`en`/`ja`/`zh`. Keys are plain language codes: `ko-KR`/`KO` count as `ko`, and a key that is not a 2-3 letter code is skipped. Limits: script detection names the script family, so Latin-alphabet languages (fr/de/es/vi) read as `en`, Ukrainian as `ru`, Persian/Urdu as `ar`, Marathi/Nepali as `hi`, and kanji with no kana as `zh`; Korean replies are trimmed at punctuation only.

## Do not change without the user

- (nothing locked yet - everything is editable; the user will say what to lock, add it here)

<!-- generated by tools/systems.py below this line - edit docs/systems.json -->

## Files (111)

- `apps/voice/README.md`
- `apps/voice/answerer.py` - Writing an answer: the prompt, the think chain, the three guards (moved out of Brain 2026-11-21; Brain inherit  [Answerer]
- `apps/voice/app.js` - (no header line - add one)  [VoiceApp]
- `apps/voice/app.json`
- `apps/voice/bench/cases.json`
- `apps/voice/bench/run_bench.py` - The voice bench - numbers before opinions (A20-6, asked 2026-08-22).
- `apps/voice/face_link.py` - The voice helper's link to the face app (Reconize): who is in front of the robot.  [FaceLink]
- `apps/voice/faq.py` - The saved answers: reading qa_data.json and finding the nearest one (moved out of Brain 2026-11-21; Brain inhe  [Faq]
- `apps/voice/first_part.py` - The first sentence of a model answer, spoken while the model writes the rest.  [FirstSentence, FirstParts]
- `apps/voice/google_voice.py` - Google AI Studio (Gemini) voices: the settings, what may be sent, and lines  [Preparing]
- `apps/voice/help/en.html`
- `apps/voice/help/help.json`
- `apps/voice/help/img/en-dark-voice-chat-box.webp`
- `apps/voice/help/img/en-dark-voice-settings-card.webp`
- `apps/voice/help/img/en-light-voice-chat-box.webp`
- `apps/voice/help/img/en-light-voice-settings-card.webp`
- `apps/voice/help/img/ja-dark-voice-chat-box.webp`
- `apps/voice/help/img/ja-dark-voice-settings-card.webp`
- `apps/voice/help/img/ja-light-voice-chat-box.webp`
- `apps/voice/help/img/ja-light-voice-settings-card.webp`
- `apps/voice/help/img/th-dark-voice-chat-box.webp`
- `apps/voice/help/img/th-dark-voice-settings-card.webp`
- `apps/voice/help/img/th-light-voice-chat-box.webp`
- `apps/voice/help/img/th-light-voice-settings-card.webp`
- `apps/voice/help/img/zh-dark-voice-chat-box.webp`
- `apps/voice/help/img/zh-dark-voice-settings-card.webp`
- `apps/voice/help/img/zh-light-voice-chat-box.webp`
- `apps/voice/help/img/zh-light-voice-settings-card.webp`
- `apps/voice/help/ja.html`
- `apps/voice/help/shots.json`
- `apps/voice/help/th.html`
- `apps/voice/help/zh.html`
- `apps/voice/idle_unload.py` - Let the Voice helper's models go from the GPU when nobody is using them.  [IdleUnloader]
- `apps/voice/index.html`
- `apps/voice/index.legacy.html`
- `apps/voice/index.template.html`
- `apps/voice/intents.py` - What a question asks for beyond its words (A45-24).
- `apps/voice/lang/en.json`
- `apps/voice/lang/ja.json`
- `apps/voice/lang/th.json`
- `apps/voice/lang/zh.json`
- `apps/voice/langs.py` - Which language a line is written in, and clean-up of heard text (moved out of service.py 2026-11-21).
- `apps/voice/listener.py` - Listening: speech-to-text for the voice helper (moved out of Brain 2026-11-21; Brain inherits Listener).  [Listener]
- `apps/voice/local_ai.py` - Start the local AI (Ollama) when something needs it, not at Windows login.
- `apps/voice/local_llm.py` - The local language model: loading, preloading, warming, unloading and one completion (moved out of Brain 2026-  [LocalLlm]
- `apps/voice/ov_whisper.py` - Thai hearing on an Intel built-in GPU / NPU through OpenVINO, only where it measured as good.  [Verdicts, _Segment, _Info, OvWhisper]
- `apps/voice/profiles.py` - Local character folders. Defaults are a snapshot; every edit belongs to a copy.  [ProfileError, SharedLock, _Hold, Profiles]
- `apps/voice/providers.py` - Online services the voice helper can hand a job to (A45-1).  [Refused]
- `apps/voice/qa_data.json`
- `apps/voice/resources.py` - Shared machine budgets for Voice loads, native threads and translation jobs.  [VoiceResources]
- `apps/voice/service.py` - The voice helper - the heavy half of the Voice app, as its own process.  [Brain, VoiceHandler]
- `apps/voice/speaker.py` - Speaking: voices, saved-sound cache, manner and the Edge/Windows engines (moved out of Brain 2026-11-21).  [Speaker]
- `apps/voice/spoken_form.py` - How a written word is SAID (2026-12-25): the speech models read "น้อง MICE"
- `apps/voice/style.css`
- `apps/voice/teasing.py` - Prepared teasing lines for small talk (2026-12-25).
- `apps/voice/think_speed.py` - How long each answering service takes on THIS machine, and how long to wait for one.  [SpeedBook]
- `apps/voice/translator.py` - Translation for the voice helper (moved out of Brain 2026-11-21; Brain inherits Translator).  [Translator]
- `apps/voice/tts.ps1`
- `apps/voice/tts_omni/README.md`
- `apps/voice/tts_omni/server.py` - The robot's own Thai voice, made on this PC by OmniVoice (user 2026-12-26).  [Handler]
- `apps/voice/tts_spark/server.py` - Thai speech WITH a feeling, on this PC (A45-25, user 2026-10-21).  [Handler]
- `apps/voice/tts_spark/setup.py` - Install the Thai voice with feeling on this PC, once (A45-25).
- `apps/voice/tts_spark/speaker.py` - Turn the user's reference clips into ONE speaker for the feeling voice.
- `apps/voice/user_voice.py` - The user's own recorded voice, as two switches (config/voice_clips.json).  [UserVoice]
- `apps/voice/voice_import.py` - Add a saved voice from a sound file (Voice page, signed-in people only).  [Refused, Imports]
- `config/gpu_vendors.json`
- `config/llm_nvidia_runtimes.json`
- `config/llm_runtime_choice.json`
- `config/local_ai.json`
- `config/perf_load.json`
- `config/perf_profile.json`
- `config/stt_openvino.json`
- `config/voice.json`
- `config/voice_clips.json`
- `config/voice_helper.json`
- `config/voice_intents.json`
- `config/voice_people.json`
- `config/voice_profiles.json`
- `config/voice_profiles/active.json`
- `config/voice_profiles/current/gestures.json`
- `config/voice_profiles/current/motions/hello.yaml`
- `config/voice_profiles/current/qa_data.json`
- `config/voice_profiles/current/voice.json`
- `config/voice_profiles/current/voice_styles.json`
- `config/voice_profiles/default/gestures.json`
- `config/voice_profiles/default/motions/hello.yaml`
- `config/voice_profiles/default/qa_data.json`
- `config/voice_profiles/default/voice.json`
- `config/voice_profiles/default/voice_styles.json`
- `config/voice_providers.json`
- `config/voice_say.json`
- `config/voice_styles.json`
- `config/voice_teasing.json`
- `llm/qa_data.json`
- `llm/test.py` - (no header line - add one)
- `main_python/voice_helper.py` - The voice helper's process, started by the hub when something needs a voice.  [VoiceHelper]
- `qc/data/voice_conversation.mjs` - (no header line - add one)  [Track, Recorder, Context]
- `requirements-openvino-export.txt`
- `requirements-torch-cuda.txt`
- `tools/ai_latency.py` - How long the local AI takes, in numbers (asked 2026-11-21: "make AI faster").
- `tools/llm_nvidia_bench.py` - Opt-in NVIDIA answer-LLM runtime evaluator and selector (vs Ollama llama.cpp CUDA).  [NvidiaRuntimeRegistry, ThaiRubricScorer, Decision, NvidiaBenchDecider]
- `tools/llm_runtime_choice.py` - Choose an Intel answer runtime from one PC's reviewed Thai benchmark report.  [RuntimeChoice]
- `tools/ollama_backend.py` - Which chip runs the local Ollama on a PC whose only GPU is built in: measured, not assumed.  [Backend]
- `tools/ollama_serve.py` - Start the local Ollama with the settings in config/local_ai.json.
- `tools/perf_load.py` - Drive the MICE apps together and time each one: alone, then all at once.
- `tools/perf_profile.py` - Sample what every MICE app costs on the PC while they all run together.
- `tools/perf_turn.py` - How long one spoken turn waits, before and after "hear early" + "pre-speak" (2026-12-01).
- `tools/stt_ov_bench.py` - Measure once per PC: may the Voice hear Thai on the Intel built-in GPU / NPU instead of the CPU?  [_ShippedListener]
- `tools/voice_clips.py` - Cut a long recording of one person into clean speech clips, measure and rank them.
- `tools/voice_idle_measure.py` - Measure what the Voice helper's idle unload frees and what waking it costs.
- `tools/voice_spark_test.py` - Does a recorded reference make the feeling voice clearer than Edge? (whisper CER)

## Depends on

- nothing

## Used by

- [app-gacha](app-gacha.md)

## Checks that test it (86)

- `check_ai_jobs`
- `check_app_help`
- `check_browser_leaks`
- `check_build_web`
- `check_face_photos`
- `check_faces_cursor`
- `check_faces_loopback`
- `check_faces_presence`
- `check_friend_api`
- `check_full_test`
- `check_gesture_legs`
- `check_gestures`
- `check_health_fast`
- `check_help_drift`
- `check_hub_stop`
- `check_installer`
- `check_job_scheduler`
- `check_llm_nvidia_bench`
- `check_llm_runtime_choice`
- `check_local_ai_on_demand`
- `check_local_ai_warm`
- `check_login_anywhere`
- `check_no_console_window`
- `check_no_gpu_priorities`
- `check_nong_sim`
- `check_old_browser`
- `check_ollama_igpu_choice`
- `check_ollama_kv`
- `check_one_app_per_pr`
- `check_page_frame`
- `check_polite`
- `check_press_feedback`
- `check_qc_receipt`
- `check_rebrand`
- `check_resource_policy`
- `check_scale_robust`
- `check_speak`
- `check_stale_build`
- `check_stt_openvino`
- `check_studio_dialogs`
- `check_table_io`
- `check_translate`
- `check_ui_needs_lang`
- `check_uninstall`
- `check_ux_audit_round2`
- `check_voice`
- `check_voice_answers`
- `check_voice_bench`
- `check_voice_conversation`
- `check_voice_early_hear`
- `check_voice_edge_fallback`
- `check_voice_edge_standin`
- `check_voice_faq_speed`
- `check_voice_fast`
- `check_voice_first_sentence`
- `check_voice_gestures`
- `check_voice_google`
- `check_voice_gpu_and_ask_speed`
- `check_voice_guard`
- `check_voice_helper`
- `check_voice_identify`
- `check_voice_idle_unload`
- `check_voice_import`
- `check_voice_intents`
- `check_voice_move`
- `check_voice_multi`
- `check_voice_one_player`
- `check_voice_one_voice`
- `check_voice_people`
- `check_voice_pre_speak`
- `check_voice_profiles`
- `check_voice_reconize`
- `check_voice_services`
- `check_voice_settings`
- `check_voice_sound`
- `check_voice_source`
- `check_voice_standalone`
- `check_voice_stt`
- `check_voice_styles`
- `check_voice_tail`
- `check_voice_talkover`
- `check_voice_teasing`
- `check_voice_think_wait`
- `check_voice_tts`
- `check_voice_user_clips`
- `check_voice_view`

Run them: `python qc/run_qc.py --no-build check_ai_jobs check_app_help check_browser_leaks check_build_web check_face_photos check_faces_cursor check_faces_loopback check_faces_presence check_friend_api check_full_test check_gesture_legs check_gestures check_health_fast check_help_drift check_hub_stop check_installer check_job_scheduler check_llm_nvidia_bench check_llm_runtime_choice check_local_ai_on_demand check_local_ai_warm check_login_anywhere check_no_console_window check_no_gpu_priorities check_nong_sim check_old_browser check_ollama_igpu_choice check_ollama_kv check_one_app_per_pr check_page_frame check_polite check_press_feedback check_qc_receipt check_rebrand check_resource_policy check_scale_robust check_speak check_stale_build check_stt_openvino check_studio_dialogs`
