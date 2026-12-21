# Systems

Find the file you are changing below, read that ONE page, and stay in it.
`python tools/systems.py which <path>` answers the same question.

Generated from `docs/systems.json` by `tools/systems.py build`.

| system | what it is |
|---|---|
| [vram-plan](vram-plan.md) | Dynamic GPU-memory planner: measures free VRAM when a model loads and places models by priority and time saved per MiB (no fixed GB tiers); spill to CPU, push out less valuable models; simulation of strategies and card sizes. |
| [job-scheduler](job-scheduler.md) | One shared priority scheduler (live work jumps the queue, background yields, aging prevents starvation) in front of the GPU/CPU; classes and limits are data. |
| [hub-resources](hub-resources.md) | Machine-local configurable CPU/GPU/RAM policy, bounded capability discovery, next-load Voice budgets and independent client display choices. |
| [hub](hub.md) | The hub program: HTTP server, the device routes (dev, modules, USB proxy, pairing, robot proxy), startup. Split into hub-* systems (A26-76, A26-93). |
| [hub-themes](hub-themes.md) | Theme packs (2026-11-23): colours + pictures installed like extensions, light/dark mode, dark picture twins. Built-ins in shared/web/themes/<id>/theme.json, installed ones beside hub_auth.json. |
| [hub-extensions](hub-extensions.md) | This PC's apps as extensions (A51-2): which apps are installed here and where, add by folder (mice-app.json, app.json or a partner template), remove/restore, update; apps whose partner is missing are hidden. |
| [hub-alone](hub-alone.md) | Every app works alone (MiceHub.exe --alone <app>, own port) AND together: the peers folder (who runs on this PC, found by ability), one-owner camera claims, the plain 'not open here' page. |
| [hub-usb](hub-usb.md) | The hub's USB serial manager (one owner of every cable) and the port probe that finds which module is on which cable. |
| [hub-flash](hub-flash.md) | Flashing a board: esptool over the cable, OTA over WiFi, chunks over the command channel, and images sent from another PC. |
| [hub-show](hub-show.md) | The hub as the show clock: the show player, live audio to a speaker, the rig's one speaking queue and its speakers, saved shows by name, stop-all. |
| [hub-apps](hub-apps.md) | The hub's routes for the app launcher, page access, partner programs and the voice helper. |
| [hub-support](hub-support.md) | Self-update, the diagnostics text and problem reports. |
| [hub-studio](hub-studio.md) | The hub's routes for Nong Studio's files, shared settings and the list of other hubs. |
| [hub-auth](hub-auth.md) | Hub logins, sessions, which pages need a login, pairing two hubs. |
| [hub-modules](hub-modules.md) | The one module list: every board once, with every route to it, and the fastest route chosen. |
| [hub-net](hub-net.md) | Finding boards and other hubs on the network, mDNS names, QR codes, choosing the fastest route. |
| [hub-media](hub-media.md) | Camera board pinouts, UVC/capability probes, and audio streaming to boards. |
| [hub-shows](hub-shows.md) | Saved shows: sequences played in series by name. |
| [hub-web](hub-web.md) | The pages the hub serves: Home/Modules, help, login, and their patch snapshots. |
| [shared-web](shared-web.md) | One stylesheet and theme set for every page (mice.css, themes), and the page parts every hub page is built from (MICE-ui.js; guide docs/web_style.md). |
| [studio](studio.md) | Nong Studio: pose editor, timeline, 3D monitor. |
| [motion-smooth](motion-smooth.md) | One smoothing stage for every move (A54-1): pass through keyframes instead of stopping on each. Python core, Studio's twin (nong/.../app_parts/motion_smooth.js, motion_smooth.json), the board's PASS (fw-nong), the tool for files made elsewhere. |
| [nong-sim](nong-sim.md) | Optional MuJoCo world: any number of Nongs play Studio sequences with servo lag, gravity and the board's clock (tools/nong_sim, user 2026-10-27). Nothing else needs it. |
| [robot-pose](robot-pose.md) | nong's own skeleton from a camera (A52-3, user 2026-10-28): keypoints on Studio's rig, camera + joint-angle fit, front/back/left/right, seen-vs-commanded check, calibration suggestions, synthetic YOLO-pose labels (tools/robot_pose). Nothing else needs it. |
| [rl-compare](rl-compare.md) | Separate experiment: RL imitation policy vs Studio's video planner on the cheer v2 dances, same servo model and collision gap, scores + side-by-side videos (tools/rl_compare, user 2026-10-27). Nothing else needs it. |
| [ai-watch](ai-watch.md) | PC helper (user 2026-10-29): watches Codex, Gemini and Claude logs for a usage limit, resumes the worker 1 minute after the reset, and on a weekly or far-away limit hands the open handoff/tasks to the next AI until they say done (tools/ai_watch.py, tools/limitwatch). Nothing else needs it. |
| [app-voice](app-voice.md) | Voice helper: speech in, answers, speech out. |
| [app-gacha](app-gacha.md) | Prize machines (gachapon): several gacha boards, kinds, hand-over when one is empty, rules per event and person (local or Google Sheet), webhooks, the prize log; and which Voice answers give a prize plus the Voice question log (A47-2, A47-3); wins in the friend's games (/play/<id>/ + apps/all-jao/link.js) and app keys for other PCs (A47-6, A47-7). |
| [app-faces](app-faces.md) | Face recognition app. |
| [app-camera](app-camera.md) | Camera app: capture, shared relay, MJPEG/JPEG stream, virtual camera output, and viewer. |
| [app-small](app-small.md) | Small apps: help, All-Jao, Photobooth, TV Remote. |
| [fw-core](fw-core.md) | Firmware shared by every board: identity, commands, RS485, WiFi/web portal, SD, OTA, PERF?. |
| [fw-web](fw-web.md) | The board's own website (WebUI.h). |
| [fw-nong](fw-nong.md) | The nong (humanoid) module: servos, joints, poses. |
| [fw-dummy](fw-dummy.md) | The dummy module: a hand-posed copy of the nong, a pot on every joint, answers POSE?. |
| [fw-gacha](fw-gacha.md) | The prize dispenser module (gachapon): one motor, one hall sensor at the loading place, magnets under the pockets; counts, turns, refuses when closed or empty (A47-1); no encoder (user 2026-10-22). |
| [fw-lift](fw-lift.md) | The lift module: motor, limit switches (encoder optional, off by default: the built lift has none), RGB, speaker. |
| [fw-cam](fw-cam.md) | The camera module (ESP32-CAM). |
| [fw-registry](fw-registry.md) | Registries: commands, modules, servos, amps, cameras, pins - and the generators that turn them into firmware tables. |
| [qc](qc.md) | The QC suite, its gate and the promotion tool. |
| [build](build.md) | Web asset and Studio builds. |
| [agents](agents.md) | Plan, handoff and multi-AI tooling: plan.py, bridge, review panel, AI entry files. |
| [bench](bench.md) | Scripts for real boards on the bench. |
| [docs](docs.md) | Plan, references, thesis sources, architecture notes, panel reports. |
| [installer](installer.md) | One-command install on a new Windows PC (any GPU or none): install.ps1 bootstrap -> tools/install_MICE.py steps (hardware, Node, Python packages, Ollama + Thai model, hearing models, friend apps, shortcuts, keep-awake, auto-start). The person picks a kind of PC (nvidia, amd, intel-nuc, cpu; config/install_profiles.json) or takes the suggestion. Safe to re-run; plain Thai/English words. |
| [full-test](full-test.md) | One-command full test of a PC (test.ps1 -> tools/full_test.py): hardware read (processor and graphics apart), full QC, the secret face zip (path, env or file window; sha256 checked, unpacked safely), a few Drive event videos, every app on every chip (run_all.py) with a report and charts; skips the speed tests when another program uses the graphics chip above 20 %, and says plainly what it left out. |
| [hub-always-on](hub-always-on.md) | Supervisor that keeps the hub running for days: restarts a crash or hang, memory limit, one planned restart a day, rotating log, disk guard (old logs/temp only), one per PC, --stop/--status. |
| [misc](misc.md) | One-off scripts and experiments kept for reference, and any loose file at the top of the tree. Move a file out of here when it becomes part of a system. |
