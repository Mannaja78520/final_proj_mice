# AIs log in to boards and the hub by themselves for tests

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: claude
Tier: hard
Kind: rules
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-25 01:54 +0700
Branch: claude/board-login-1224
Last commit: 00cb60d5
Plan: -

## Goal
AIs log in to boards and to the hub by themselves for lab tests. The person types a password once per PC, never again unless it changes.

## Requirements and decisions
- 2026-12-24 20:33 (user, project thread): make the login tool really exist for every AI. On a new PC, or when the password was changed and the saved one is refused, tell the user to type it in PowerShell or cmd.
- 2026-12-24 20:38 (user): put the tool and the rule in git now. A person logging in the first time on a new PC is fine.
- 2026-12-24 20:39 (user, agreed): only the tool and the rule go in git, never the password (public repo). A login on the web page does not give the AI the password, so a new PC needs it typed once for the AI.
- Earlier (user): use the saved lab login for nong and the other lab boards, never ask the user to log in by hand.
- Found: the old helper lived only in an ignored `.local/` folder on one PC, so no other AI could know it. The lab tests always used the shipped hub password.

## Doing now
Plan (one PR, one coherent change):
1. New `tools/board_login.py`. Commands: `setup <address>|hub`, `login`, `forget`, `get`, `post`. Importable `login(host)` gives a logged-in session.
   - Password: only in Windows Credential Manager. Order: this address, then the "every board" entry, then the old helper's entry (so nobody types again). For the hub: saved entry, else the shipped default.
   - One try. A refused password is remembered (address and entry time, no secret), so later AIs do not try again until `setup` ran.
   - Then print ONE line that works in PowerShell and cmd. `setup` hides typing, checks the password first, saves only a right one, and refuses to run without a real keyboard.
   - Safety: private addresses only, no redirects, no proxy, "every board" password only to a device that answers like a MICE board, no cookie on disk, no password in output.
2. Lab tools use it instead of the shipped password: `tools/lab_tests/core.py`, `tools/lab_tests/fake.py`, `tools/rs485_test.py`, `tools/bench_nongpins.py`, `tools/bench_perf.py`; text in `config/lab_noncam.json`. The session address is taken over, so the cookie also works for `localhost`.
3. New `qc/checks/check_board_login.py` with a fake board, a fake hub and a fake store: one try, no password in output, no redirect, no public address, a page that answers 200 is not a login, `localhost`, other hub ports, no Windows store, `forget every`.
4. Rule: `docs/ai_rules/safety_and_repos.md`, `docs/ai_rules/packs/friend_and_public.md`, `docs/ai_rules/packs/qc_and_merge.md`, `handoff/memory/robot-lab-rules.md`, `HANDOFF.md`; generated files by `tools/build_ai_rules.py`. Friend and Prasan rule files stay as they are: those repos have no boards. Split app repos get the new `AI_RULES.md` from the hourly sender. After the edit `python tools/share_rules.py confirm` writes `tools/shared_rules/checked.txt`.
5. `docs/systems.json`, `python tools/systems.py build`, and the change log.
6. Found in the diff review: the packed program must carry the tool (`MICEHub.spec`, `main_python/build_stamp.py`, `qc/checks/check_lab_test_api.py`).

Risks: a wrong login could lock the hub (5 tries), so one try and a remembered refusal; a fake device on the same WiFi could ask for the shared password, so the board check and private-address rule reduce it but plain HTTP cannot remove it.
Not doing: a password in git, a login on friend apps, any motor movement in this task.
- Added while testing: `qc/checks/check_ai_watch.py` waits up to 80 s for the idle-priority test watcher to stop. With every QC lane busy it needed over 20 s and was killed, so this check failed in 2 of 3 full `--changed` runs and passed 66/0 alone. The real watcher setting stays 20 s.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: 4b33287e

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `AGENTS.md` | generated | modified | by its builder | d0ea9110 |
| `AI_RULES.md` | generated | modified | by its builder | d0ea9110 |
| `CLAUDE.md` | generated | modified | by its builder | d0ea9110 |
| `GEMINI.md` | generated | modified | by its builder | d0ea9110 |
| `HANDOFF.md` | the login rule | modified | read again | d0ea9110 |
| `MICEHub.spec` | - | modified | not run | caa61559 |
| `config/lab_noncam.json` | text | modified | check_lab_noncam 14/0 | d0ea9110 |
| `docs/CHANGELOG.md` | generated | modified | by its builder | e2d2be0b |
| `docs/ai_rules/packs/friend_and_public.md` | the login rule | modified | read again | cbd5baa7 |
| `docs/ai_rules/packs/qc_and_merge.md` | the login rule | modified | read again | d0ea9110 |
| `docs/ai_rules/safety_and_repos.md` | the login rule | modified | read again | d0ea9110 |
| `docs/changelog/entries/2026-12-24-board-login.md` | change log | added | check_changelog 12/0 | cbd5baa7 |
| `docs/systems.json` | generated | modified | by its builder | cbd5baa7 |
| `docs/systems/hub-auth.md` | generated | modified | by its builder | a09b23d2 |
| `docs/systems/installer.md` | generated | modified | by its builder | d0ea9110 |
| `docs/systems/motion-smooth.md` | generated | modified | by its builder | d0ea9110 |
| `handoff/memory/robot-lab-rules.md` | the login rule | modified | read again | cbd5baa7 |
| `main_python/build_stamp.py` | - | modified | not run | caa61559 |
| `qc/checks/check_ai_watch.py` | longer stop wait in the test only | modified | not run | 43d8a765 |
| `qc/checks/check_board_login.py` | check with a fake board, hub and store | added | 44/0 | caa61559 |
| `qc/checks/check_lab_test_api.py` | - | modified | not run | caa61559 |
| `tools/bench_nongpins.py` | logs in with the tool | modified | check_bench_nongpins 8/0 | 6a71ed59 |
| `tools/bench_perf.py` | says which login to use | modified | pyflakes | d0ea9110 |
| `tools/board_login.py` | the login tool | added | check_board_login 44/0, 5 of 5 breaks caught | caa61559 |
| `tools/lab_tests/core.py` | logs in with the tool | modified | check_board_login 44/0 | caa61559 |
| `tools/lab_tests/fake.py` | fake hub fits the new login | modified | check_board_login 44/0 | d0ea9110 |
| `tools/rs485_test.py` | logs in with the tool | modified | pyflakes | d0ea9110 |
| `tools/shared_rules/checked.txt` | confirmed after the rule edit | modified | check_share_rules 71/0 | cbd5baa7 |

## Next
Plan review is finished (2 rounds) and its points are done. Left: `--changed` QC, diff review by another vendor until APPROVE, PR, merge, close this task, `python tools/share_rules.py run`, tell man.
No real board or motor command now: man is at home (2026-12-24 22:54).

## Blocked
nothing

## Plan review
- Round 1, gemini: CHANGES
  - Missed rule-sync step: editing `docs/ai_rules/` changes `rules_digest()`, so [check_share_rules.py](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/qc/checks/check_share_rules.py#L259) fails unless [checked.txt](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/tools/shared_rules/checked.txt) is updated with `python tools/share_rules.py confirm`.
  - Missed caller / wrong target in step 2: [bench_perf.py](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/tools/bench_perf.py#L34-L56) still hardcodes shipped board logins (`admin123`, `manny/12345678`), whereas [fake.py](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/tools/lab_tests/fake.py) has no password and needs no edit.
  - Broken `Hub.login()` and cookie-host mismatch: [core.py](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/tools/lab_tests/core.py#L95-L103) uses `sys.path` without `import sys`; [board_login.py](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/tools/board_login.py) posts to resolved `self.ip` (`127.0.0.1`), so cookies stored in `Hub.jar` are not sent to `localhost` or `.local` URLs, and `_shipped_hub()` skips non-8642 hub URLs (`place.key != "hub"`).
  - Non-Windows CI trap: `login()` in [board_login.py](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/tools/board_login.py) instantiates `WindowsStore()` before checking `_shipped_hub()`, breaking hub default fallback on Linux (`check_lab_noncam` runs on Linux, not `windowsOnly` in [qc_speed.json](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/qc/data/qc_speed.json)).
  - Un-forgettable `EVERY_BOARD` and weak success check: `forget` parses via `Place()`, which rejects `*`, leaving the shared every-board entry un-removable; `_try()` accepts any non-JSON `200` (`answer.get("ok", True) is not False`), letting a non-MICE `200` pass `setup` (require `ok is True` and a session cookie).
  - Docs/config gaps: [HANDOFF.md](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/HANDOFF.md) is at 147/150 lines ([check_handoff_first.py](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/qc/checks/check_handoff_first.py#L23)), [lab_noncam.json](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/config/lab_noncam.json#L177-L179) `need.login.no` contradicts `setup hub` by telling users to run `hub_reset_password.py`, and step 5 needs `python tools/systems.py build`.
  - Missing tests in step 3: `check_board_login.py` should also test `localhost` cookie-jar reuse with `Hub`, non-8642 hub URLs, non-JSON `200` rejection, and `forget *`.
- Round 2, gemini: CHANGES
  - Round 1 fixes are in place (`checked.txt`, `bench_perf.py`, `core.py` `sys`/host, non-Windows fallback, `forget every`, strict `_try`), leaving these verified gaps:
  - [board_login.py](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/tools/board_login.py#L122-L126), [L258-L262](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/tools/board_login.py#L258-L262), [L353](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/tools/board_login.py#L353): `setup_line()` prints `setup <host>:<port>` without a hub flag and `_run()` calls `Place(args.where)` with `hub=None`, so any non-8642 hub (`lab_noncam.py --hub`, `bench_nongpins.py <url>`, `--alone` apps) sets `place.hub=False` and posts form-encoded `pass=` instead of JSON `password`, which [main.py](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/main_python/main.py#L2745-L2749) rejects with 401 (and `forget`/`login` key `"board ..."` instead of `"hub ..."`). Fix: add `--hub` to CLI and emit it in `setup_line()` when `place.hub and place.key != "hub"`.
  - [check_board_login.py](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/qc/checks/check_board_login.py#L238-L241): tests `core.Hub("http://" + changed.where).login()` on a non-8642 port but only checks `"setup" in why` without running the printed `setup` command against `changed`, missing the CLI bug above.
  - [bench_nongpins.py](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/tools/bench_nongpins.py#L28-L39): `_post()` is unused dead code, and `_get()` still calls bare `urllib.request.urlopen` instead of `session.get()` (skipping `ProxyHandler({})`).
  - [board-login-1224.md](file:///E:/final_proj/MICE/mice_system/.staging/board-login-1224/handoff/tasks/board-login-1224.md#L42-L50): `## File status` is empty and `Last commit: -` despite `## Next` saying code/rules/texts are committed; run `python tools/handoff.py sync`.

Plan decision: claude - go on with the plan. All four points of round 2 were right and are done: `setup` has `--hub` and the printed line carries it for a hub on another port, the check runs that printed line, the dead and bare requests in `tools/bench_nongpins.py` are gone, and the file table is filled.
