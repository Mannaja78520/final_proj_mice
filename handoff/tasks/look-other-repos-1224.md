# Look at a changed page in Prasan and the friends' apps too

Owner:
Conversation:
Lease-until:
Status: doing
Waiting-for:
Updated: 2026-12-24 05:08 +0700
Branch: claude/look-other-repos-1224
Last commit:
Plan: claude 2026-12-24
Tier: normal
Kind: rules

## Goal
Every AI looks at a page after changing it, in every repo we work in. Today only MICE asks for it.

## Requirements and decisions
- User 2026-12-23 23:50: every AI that changes a web page or an app must open it and look, it can work and still look odd to a customer.
- User 2026-12-04/10/12: a friend's own rules come first and nothing of ours is forced into a friend's repo.

## Plan
1. `tools/web_look.py --repo <folder>`: the same shoot, review, answer and status for another repo. The app must already run (`--base`). Without `--repo` nothing changes.
2. The record goes to `tests/web_look.json` only when that repo already keeps one (Prasan). For a friend's repo it stays in `.local` on this PC.
3. That record holds a digest of every screen file, so Prasan's own test can compare without git or MICE. A private address after `#` is not written down.
4. The MICE test password is not sent to another app.
5. `docs/ai_rules/packs/ui_design.md`: one line that says how, and that no picture with a real face, name or chat goes to another AI.
6. `check_web_look`: a throwaway repo proves 1 to 3. Then one real run on Prasan with made-up chats, and Prasan's own test in its own PR.
7. Compiled pages (.tsx, .jsx, .vue): the browser never gets the source lines, so the words inside the new lines are compared. No words = printed as "not checked".
8. Prasan keeps one record for all branches: answers and rounds of another branch are dropped.
9. Two Prasan branches at once: merge main first, then shoot and review again. The record conflicts on purpose, since nobody has seen the merged page yet; Prasan's CI runs on the merge result, so it is red before the merge and not after.
10. Pictures and records of other repos go to the main checkout's `.local`, so they outlive the task worktree.
11. CSS of an app with compiled pages is "not checked" too. For its pages every visible new word must be in the build; class names do not count.
12. A record also holds files that are not in git yet, and its name holds a hash of the folder path and the branch.
13. A repo without origin/main stops with a clear error; `--since <commit>` names what to compare with.

Risk: a friend's repo is not blocked by a machine, only by the rule. A block would need a hook in the friend's clone, which would also stop the friend's owner; not done.
Undo: remove the `--repo` option and the rule line.

## Facts found
- Prasan shows real chats of this PC. `tests/demo_app.py` (Prasan) starts it with a temporary home and three made-up chats.

## Plan review
- Round 1, claude: CHANGES
  - 1. **Wrong assumption: "the same shoot" works in friends' repos.** `loaded()` (`tools/web_look.py:175`) needs half of the source lines word for word in the browser's answer. Photobooth, Photobooth-APOE and Face_Regonize are Vite + TSX, so compiled code never matches. Every `.tsx` change there reports "no picture shows its new lines", even when the page is new. Use another proof for built apps (for example, the build is newer than the source), or say "not checked".
  - 2. **Old answers hide new faults in Prasan.** Line 383 copies `answers` from the old record. MICE has one record per branch, but Prasan has one `tests/web_look.json` for all branches. One answer to "web/app.js: no picture shows its new lines" silences that same line in every later task, also for a real old copy. Drop the old answers when the branch or `screens` changes.
  - 3. **`rounds` never resets in Prasan, for the same reason.** The record in `worktrees/prasan-web-look` already says `"rounds": 2`. The next task is told "Two rounds are done ... stop" (line 450) before its first review.
  - 4. **Two Prasan branches at once will clash.** Both rewrite the same JSON, so they conflict. The merged `web/` files can also match neither `files` digest, which turns Prasan's test red after the merge. The plan needs a step: merge main first, then shoot and review again.
  - 5. **A friend's record can be lost.** `pictures()` (line 159) uses `CODE/.local`, and `CODE` is the MICE task worktree. Another worktree cannot see the record, and removing the worktree deletes it. Store it in the main checkout's `.local`.
  - 6. **Missing tests.** `check_web_look` does not test that the part after `#` is removed (step 3) or that the password is not sent (step 4). Add both, plus a second Prasan branch (points 2 and 3) and a TSX file (point 1).
  - (a fresh chat of the writer's own AI: no other one was free)
- Answers to round 1: 1 = step 7, 2 and 3 = step 8, 4 = step 9, 5 = step 10, 6 = tests for the private address, the password, a second branch and a compiled page (`check_web_look` 51 passed, 0 failed).
- Round 2, claude: CHANGES
  - 1. **Compiled CSS still gives a false fault (step 7 is incomplete).** `COMPILED` (`tools/web_look.py:38`) leaves out `.css`, so CSS goes through `loaded()`, which needs the source lines word for word. Photobooth serves Vite's `dist`, where CSS is minified, and it has dozens of `*.module.css` files. Every CSS change there reports "no picture shows its new lines". Print "not checked" for CSS in a built app, and add a test.
  - 2. **An old build can pass as new.** `loaded_built()` (line 208) needs only half of the words, and `shown_words()` also counts `className` strings. In the check's own example, an old bundle with `className:"text-xl font-bold",children:"Old title"` scores 1 of 2 and returns True. The test misses this because its old bundle has no class. Ignore class names, require all visible words, and add this case.
  - 3. **A new Prasan file gets "complete", then its test is red.** `whole()` (line 108) uses plain `git ls-files`, which skips untracked files. Prasan's `test_web_look.py:43` uses `rglob`, which finds them. If you shoot before `git add`, `status` says "complete, commit". Add `--others --exclude-standard`, and a test.
  - 4. **Records of two copies or branches can overwrite each other (step 10).** The key is only folder name + branch (line 168): `C:\Photobooth\Dummy\app` and `C:\Photobooth\Main\app` both become `app-main`. `with_suffix` (line 154) also cuts after the last dot, so branches `fix-1.2` and `fix-1.3` share one record, and `carried()` then keeps the old answers. Add a short hash of the full path, and append the suffix instead.
  - 5. **`status` can say "complete" when nothing was compared.** Without `origin/main`, `screens()` returns `{}` (line 124) and `gap()` returns `''`. `C:\Photobooth\Main\app` has no `origin` remote. For a friend's repo only the rule protects, so this must be an error: "no origin/main, cannot compare".
  - (a fresh chat of the writer's own AI: no other one was free)
- Answers to round 2: 1 and 2 = step 11, 3 and 4 = step 12, 5 = step 13, each with its own test (`check_web_look` 64 passed, 0 failed).
Plan decision: claude - go on; all five points of round 2 were right and are fixed with a test each.
