# Send the newest rules and skills to every repo by itself

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner:
Tier: hard
Kind: project
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 14:50 +0700
Branch: claude/share-rules-1224
Last commit:
Plan:

## Goal
The user, 2026-12-24 14:41, about the friend repos having the 10 December rules: "use the latest; why was it not sent along?"
Nothing in MICE ever sent rules or skills to other repos. Make it happen by itself every time they change.

## Requirements and decisions
- 2026-12-24 (user): the friend repos, Prasan and the split apps get the newest rules and skills.
- 2026-12-24 (user, earlier the same day): skills must work for every AI (Claude, Codex, Gemini).
- Standing rules: a friend repo's own rules come first and are never overwritten; no secrets; land by pull request, never push to main.
- 2026-12-10 (user): a split app carries its app rules with the full MICE rule file below. Kept: the text still comes from tools/split_app.py.

## Plan
1. `tools/share_rules.py`: for each repo in `config/shared_rules.json`, build the wanted files from `origin/main`, compare them with the
   repo's main by git blob id, and open or renew ONE pull request (branch `mice-sync/rules`, label `auto-merge`) only when something differs.
   A record in the repo (`.agents/mice-shared.json`) says what we wrote. A file edited in the repo is kept and named in the pull request.
   An entry file (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`) of a friend repo is only added when missing. App code is never touched.
2. Texts for friend repos live in `tools/shared_rules/`. Split apps use the text `tools/split_app.py` already makes (moved into one function).
3. `tools/split_template/run_qc.py` must not read the copied skills as app code (they hold example emails and scripts).
4. Trigger: `tools/rc_watchdog.ps1` starts `share_rules.py run` when `.local/share_rules_next` is missing or in the past (once an hour).
   No GitHub Action: it would need a stored key that can write to 13 repos. The PC's own `gh` sign-in is used.
5. `qc/checks/check_share_rules.py`: decision table on throwaway git repos with no network, and a reminder: when `docs/ai_rules/` changes, QC
   fails until the short friend text was looked at again (`share_rules.py confirm`).
Files: `tools/share_rules.py`, `config/shared_rules.json`, `tools/shared_rules/*`, `tools/split_app.py`, `tools/split_template/run_qc.py`,
`tools/split_template/RULES.md`, `tools/rc_watchdog.ps1`, `qc/checks/check_share_rules.py`, `docs/systems.json`, `docs/changelog/`.
Risks: overwriting a repo's own text (record + blob compare, unknown = keep); many small pull requests (one branch per repo, renewed);
a private file leaking (only listed paths of the public MICE main are read).
Done when: QC is green, a real run opens the 7 split-app pull requests, and a second run says every repo is up to date.

## Doing now
The files in the plan, all written and tested on throwaway repos; a dry run against the 13 real repos gave the expected lists.
Added after the first plan:
- `config/split_apps.json` - the split day is data now, so a rebuild writes the same text (`check_split_app`).
- `tools/code_map_for.py` - skills are not listed as app code (`check_split_app`).
- `tools/publish_split.py` - leaves the files the sender owns alone (`check_split_app`).

## File status
| File | Change | State | Verification | Commit |
|---|---|---|---|---|
| `tools/share_rules.py`, `config/shared_rules.json`, `tools/shared_rules/` | the sender, its list, its texts | done | `check_share_rules`, dry run on 13 repos | branch head |
| `tools/split_app.py`, `config/split_apps.json`, `tools/publish_split.py` | fixed split day, one text builder, shared files left alone | done | `check_split_app` | branch head |
| `tools/split_template/RULES.md`, `tools/split_template/run_qc.py`, `tools/code_map_for.py` | skills named, not read as app code | done | `check_split_app` | branch head |
| `tools/rc_watchdog.ps1` | starts it once an hour | done | `check_rc_watchdog` | branch head |
| `qc/checks/check_share_rules.py`, `check_split_app.py`, `check_rc_watchdog.py` | tests | done | QC | branch head |

## Next
1. Second AI reads the plan, then build, test, pull request.

## Blocked
- nothing

## Plan review
- Round 1, gemini: CHANGES
  - 1. Daily false PRs: [split_app.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/split_app.py#L100-L101) stamps `date.today().isoformat()` into [RULES.md](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/split_template/RULES.md#L4), so blob-ID comparison will differ every day and renew all 7 split-app PRs daily; preserve the repo's split date or remove `{date}`.
  - 2. Split-app CI failure on existing repos: updating [run_qc.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/split_template/run_qc.py#L18) only fixes future splits, while the 7 live repos' old `qc/run_qc.py` still scans `.agents/skills/` in `secrets()`/`code_map()` and blocks auto-merge unless `share_rules.py` also syncs `qc/run_qc.py`; [code_map_for.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/code_map_for.py#L15) must also skip `.agents/`.
  - 3. `.mice-split.json` bootstrap & conflict: the 7 split apps have no `.agents/mice-shared.json` yet, so "unknown = keep" will skip their existing `CLAUDE.md`/`AGENTS.md`/`GEMINI.md`/`AI_RULES.md`; and editing them without updating `.mice-split.json` makes [publish_split.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/publish_split.py#L53-L77) mark them `keep_edited` forever (and vice versa).
  - 4. Open-PR renewal loop: comparing only against `main` will force-push `mice-sync/rules` every hour (and fail the second-run "up to date" check) while a PR is still open; compare against the existing `mice-sync/rules` branch head too before pushing.
  - 5. Friend repos (`auto-merge` & 10 Dec rules): repos in [install.json](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/config/install.json#L86-L118) and [board_repos.json](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/config/board_repos.json#L5-L9) belong to `ChocolateOwO`/`Kittifirst` and lack MICE's `auto-merge` label/workflow (make `auto-merge` per-repo opt-in), and "only add entry files when missing" leaves existing 10 Dec `CLAUDE.md`/`AGENTS.md`/`GEMINI.md` stale unless the plan defines how their synced rules file is loaded.
  - 6. Watchdog concurrency & acceptance gap: [rc_watchdog.ps1](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/rc_watchdog.ps1#L308-L335) ticks every 3 min asynchronously, so `share_rules.py run` needs a lock and must bump `.local/share_rules_next` before running (like [idle_improve.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/idle_improve.py#L298-L303)) without breaking the `elseif` check in [check_rc_watchdog.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/qc/checks/check_rc_watchdog.py#L218); "Done when" also skips verifying Prasan and the friend repos.

Plan decision: claude - all six points are right and are taken into the plan. How:
  - 1. The split day is now data (`split_on` in `config/split_apps.json`), so a rebuild writes the same text.
  - 2. The split repos also get the new `qc/run_qc.py` and both workflows; it and `tools/code_map_for.py` skip `.agents/`.
  - 3. A copy counts as ours when its git blob id was ever in MICE history or is in the `earlier` list. `publish_split.py --update` leaves the files in `.agents/mice-shared.json` alone.
  - 4. The commit message carries a key of the changes. Same key on an open pull request: nothing is pushed.
  - 5. Label and workflow exist in the friend repos (three pull requests merged by them today). Five public split repos have no auto-merge workflow yet: the user merges the first one, which brings it.
  - 6. One lock file, and the watchdog writes the next time before it starts. Friend repos and Prasan are part of "done".
- Round 2, gemini: CHANGES
  - 1. `auto-merge` override on renew: [share_rules.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/share_rules.py#L223-L225) calls `self.label()` inside `renew()`, re-adding `auto-merge` even after a person removed it to hold the PR ([auto-merge.yml](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/split_template/.github/workflows/auto-merge.yml#L3)); apply the label in `open()` only.
  - 2. Hourly 13-repo clone loop & missing config sources: [share_rules.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/share_rules.py#L286-L288) and [share_rules.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/share_rules.py#L322-L348) never skip when `origin/main` has not changed since the last clean run, so once `changed_at` is >2h old every hourly tick clones all 13 GitHub repos forever; `Source.sources()` ([share_rules.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/share_rules.py#L91-L96)) also omits `config/shared_rules.json` and `config/split_apps.json`.
  - 3. CRLF/LF blob mismatch: [share_rules.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/share_rules.py#L88-L89) (`Source.text`) keeps raw `\r\n`, while [split_app.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/split_app.py#L69-L71) normalizes to `\n`; since [manifest.json](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/docs/ai_rules/manifest.json#L4-L49) renders rule files with `"newline": "crlf"` (and there is no `.gitattributes`), Linux/cloud commits will break the "same bytes" invariant unless `Source.text` normalizes `\r\n` to `\n`.
  - 4. Kept split-repo rule files can be overwritten by `publish_split.py`: [share_rules.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/share_rules.py#L172-L173) omits locally-edited files from `.agents/mice-shared.json`, so [publish_split.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/publish_split.py#L62-L77) does not exclude them and on repos without `.mice-split.json` (all 7 live repos) puts a kept `CLAUDE.md` in `first` and overwrites it; exclude all `split` shared-rule paths directly.
  - 5. Fresh-clone watchdog ordering: [rc_watchdog.ps1](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/rc_watchdog.ps1#L354) writes `.local\share_rules_next` before `$LocalDir` is created at [rc_watchdog.ps1](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/tools/rc_watchdog.ps1#L377), silently throwing and skipping the first tick.
  - 6. Missing test coverage in [check_share_rules.py](file:///E:/final_proj/MICE/mice_system/.staging/share-rules-1224/qc/checks/check_share_rules.py#L114-L210): `rounds()` never exercises `todo["delete"]` through `prepare()`/`git update-index`, and `run()`/`_run()` (quiet-hours wait, unchanged skip, failure retry backoff, state persistence) is untested.

Plan decision: claude - all six points of round 2 are right and are fixed in the code, each with a test. How:
  - 1. Renewing a pull request no longer sets the label again.
  - 2. A repo that got this version is looked at once a day, not every hour. The two config files count as sources.
  - 3. Rule texts are sent with plain line ends.
  - 4. Files kept as edited are named in `.agents/mice-shared.json`, and `publish_split.py` leaves them alone.
  - 5. The watchdog makes `.local` before it writes the next time.
  - 6. Tests now cover a removed file and the whole hourly run: waiting, skipping, a failure, the retry and the off switch.
