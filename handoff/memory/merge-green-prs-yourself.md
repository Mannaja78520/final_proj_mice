---
name: merge-green-prs-yourself
description: Mark your own green PR ready and add auto-merge yourself, also in the split app repos
metadata:
  type: feedback
---

The user does not want to press merge buttons. When the checks of a PR you made pass, mark it ready and add the label `auto-merge` yourself. This covers the user's own split app repos too (user 2026-12-23).

**Why:** asked to press Ready by hand, the user answered: do it yourself, you have permission.
**How to apply:** `gh pr merge`, pushes to main and friend repos stay off limits. If a permission check blocks the step, report it; do not look for another way.
