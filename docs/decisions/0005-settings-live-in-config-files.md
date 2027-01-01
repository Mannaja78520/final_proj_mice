# 0005. Settings, lists and choices live in config files, not in code

**Status:** Accepted (user, 2026-10-21), written down on 2027-01-01.

## Context

The rig keeps getting new modules, apps, providers and languages. Each one should
be added or changed without editing code.

## Decision

- Settings, lists and choices go in `config/*.json` and registries, with one source
  and no copies.
- Factory values that ship are `*.default.json`; values a user sets stay out of git.
- This applies to new work. Old code is not rewritten only for this.

## Consequences

- The next entry is usually a data edit (friends' programs: [0001](0001-friend-programs.md)).
- Code must read the file and cope with a missing or new entry.

Source: `HANDOFF.md`, hard rule 8.
