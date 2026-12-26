# Make the Codex availability check load as little as possible

<!-- header lines are written by the program (new / claim / renew / sync); add no other line or field here -->
Owner: gemini
Queue-reason: Local QC waits for safe available memory; resume verification and merge PR 739
Queue: auto
Kind: project
Conversation: auto-202612260916
Lease-until: 2026-12-26 17:01 +0700
Status: doing
Waiting-for:
Updated: 2026-12-26 16:16 +0700
Branch: claude/codex-ping-tokens
Tier: normal
Last commit: e7680d97
Plan: -

## Goal
The user (2026-12-26, project chat): "GPT has reset; whatever you said you would do with it, go ahead". Open item from the token thread: the Codex "is it usable" check still loads far more than the one word it needs (Claude's was fixed in PR 730).

## Requirements and decisions
- 2026-12-26, user (project chat): hand the open Codex items to Codex.
- 2026-12-26, plan: do not touch face boxes, Hub camera, voice, or local summary/model trials; other threads own them.

- 2026-12-26, user: do not repeat repo baseline; board command is the baseline finding; approximately 57k from token thread was not re-measured. Use isolated ping folder and retain limit detection.

## Plan and ownership
1. Record the observed repo-folder board command and the unverified token-thread figure, per user decision.
2. Use the previously measured isolated folder and flags; retain rollout records and limit detection.
3. Verify a real ping, regression checks, QC and merged PR.
- Owns: config/ai_agents.json (codex ping only), tools/limitwatch/ if the folder must change, the matching check under qc/checks/, the change-log entry, docs/experiments/experiment-records.md.

## Acceptance
- Record the observed board command and the reported ~57k figure as not re-measured, plus the existing scratch-folder measurements.
- The new argv answers once for real; limit detection still covered by a check.
- QC --changed green, PR with label auto-merge merged.

## Doing now
Change `tools/limitwatch/pinger.py` to use a temporary folder selected by `config/ai_agents.json` for the Codex ping; verify isolation and usage-limit detection with `qc/checks/check_ai_watch_lease.py`, a real ping, and QC --changed. Record prior measured scratch result and baseline finding.

## File status
<!-- written by tools/handoff.py sync; you write only the Change and Verification cells -->
Baseline: ecbd0bda

| File | Change | State | Verification | Commit |
| --- | --- | --- | --- | --- |
| `config/ai_agents.json` | isolated Codex ping settings | modified | check_ai_watch_lease pass | e7680d97 |
| `docs/CHANGELOG.md` | generated changelog | modified | built | e7680d97 |
| `docs/changelog/entries/2026-12-26-codex-ping-isolation.md` | changelog | added | not run | e7680d97 |
| `docs/experiments/experiment-records.md` | record prior findings | modified | recorded | e7680d97 |
| `qc/checks/check_ai_watch_lease.py` | isolation and limit regression | modified | 52 passed | e7680d97 |
| `tools/limitwatch/pinger.py` | isolated ping cwd | modified | real ping available; check_ai_watch_lease pass | e7680d97 |

## Facts found
- 2026-12-26 15:37 +0700: baseline repo-folder ping (`gpt-6-luna`, prompt `ok`) followed repo instructions and launched a board command; stopped before completion. No rollout token_count was recorded. Do not repeat with unrestricted tools. Git worktree remained clean.
- 2026-12-26 15:38 +0700: empty temporary folder, `--ignore-user-config --ignore-rules --sandbox read-only`, same model and prompt: answered once; rollout token_count input 12274, cached 6272, output 15. This is not a completed repo-folder baseline.
- config/ai_agents.json codex "ping": codex exec --skip-git-repo-check -m {cheap_model} -c model_reasoning_effort=low {prompt}.
- 2026-12-26 one call from an empty scratch folder, gpt-6-luna: input 15150 (cached 11520), output 5. Not yet measured from the repo folder.

## Done
- Isolated Codex ping and read-only rule-free flags; real ping returned available on 2026-12-26 15:45 +0700. check_ai_watch_lease passed 52 checks.

## Next
1. Once memory permits, run `python qc/run_qc.py --changed --quiet`, verify the latest commit and GitHub QC; mark PR #739 ready and follow auto-merge through delivery.

## Blocked
- 2026-12-26 16:16 +0700: local changed QC stopped after waiting on the machine memory guard (about 1 GB free vs 6 GB required); do not bypass the guard or stop other owners' processes. GitHub quick and full QC passed for 8a9c7f42. PR #739 is draft with auto-merge label.

## Plan review
- Round 1, gemini: CHANGES
  - [pinger.py:125-128](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/tools/limitwatch/pinger.py#L125-L128): `TemporaryDirectory(prefix="ai-ping-")` omits `ignore_cleanup_errors=True`, while `_kill_tree` ([pinger.py:52-66](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/tools/limitwatch/pinger.py#L52-L66)) kills children without waiting; on Windows timeout a lingering `.cmd`/`node` CWD handle raises `PermissionError` on exit, aborting `ping()` before state update and skipping remaining agents in `tick()` — pass `ignore_cleanup_errors=True` and wait briefly on killed kids.
  - [codex-ping-tokens.md:22](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/handoff/tasks/codex-ping-tokens.md#L21-L24): Plan step 2 lists `--ephemeral`, which conflicts with [quota.py:295-330](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/tools/limitwatch/quota.py#L295-L330) (`codex_rollout` reads `~/.codex/sessions/**/*.jsonl`) and Plan step 1's rollout `token_count` check — drop `--ephemeral` from the plan unless rollout quota refresh is confirmed unaffected.
  - [codex-ping-tokens.md:22](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/handoff/tasks/codex-ping-tokens.md#L21-L24) & [experiment-records.md:4663-4667](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/docs/experiments/experiment-records.md#L4663-L4667): Shipped after 1 combo still loading 12,274 input tokens without trying Plan step 2's `--disable <feature>` rounds or recording flags for the 15,150-token run — run a recorded empty-folder control and up to 2 `--disable` rounds (stop if gain < 2%).
  - [check_ai_watch_lease.py:118-146](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/qc/checks/check_ai_watch_lease.py#L118-L146): Missing tests that non-isolated agents (`claude`, `gemini`, `claude_agy`) still run with `cwd == repo_root` and that an isolated ping timeout/cleanup error still records `unknown` and lets `tick()` finish.
  - [experiment-records.md:4663](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/docs/experiments/experiment-records.md#L4663): `### 2026-12-26 ? Codex availability ping context` has a broken dash and level-3 heading that nests Codex ping under the preceding Voice section — change to `## 2026-12-26 Codex availability ping context`.

- Response: Cleanup uses ignore_cleanup_errors and OSError becomes an unclear ping; other agents retain their cwd. The user replaced the baseline requirement and requested the isolated folder, so further optimization trials are not required. No ephemeral flag is used. The experiment heading was corrected; the missing flags are explicitly unknown.
- Round 2, gemini: APPROVE
  - No blocking issues found above 80% confidence after weighing Round 1 responses against the code:
  - [pinger.py:125-133](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/tools/limitwatch/pinger.py#L125-L133) isolates only `isolated_cwd` agents with `ignore_cleanup_errors=True` and turns `OSError` into an unclear (`unknown`) ping without aborting `tick()`.
  - [ai_agents.json:257-273](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/config/ai_agents.json#L257-L273) omits `--ephemeral` (preserving `codex_rollout` in [quota.py:295-330](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/tools/limitwatch/quota.py#L295-L330)), adds `--sandbox read-only` (matching `only_asked()` in [brief.py:39-48](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/tools/limitwatch/brief.py#L39-L48)), and stays compatible with [check_models.py:84-88](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/tools/check_models.py#L84-L88).
  - [check_ai_watch_lease.py:134-143](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/qc/checks/check_ai_watch_lease.py#L134-L143) covers isolated empty cwd + cleanup, non-isolated agent cwd retention, and limit detection, while [check_direct_gate.py:173-231](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/qc/checks/check_direct_gate.py#L173-L231) covers Codex ping timeouts and `OSError` against the real config.
  - [experiment-records.md:4663-4667](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/docs/experiments/experiment-records.md#L4663-L4667) and [2026-12-26-codex-ping-isolation.md](file:///E:/final_proj/MICE/mice_system/.staging/codex-ping-tokens/docs/changelog/entries/2026-12-26-codex-ping-isolation.md) match the user's updated baseline decision and changelog rules.
