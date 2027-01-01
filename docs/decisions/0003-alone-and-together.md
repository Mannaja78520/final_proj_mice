# 0003. Every app works alone and together, from one code base

**Status:** Accepted (user, 2026-11-23), written down on 2027-01-01.

## Context

Somebody may open only the face app, or only Voice, with no hub. When other MICE
programs run, they should still help each other.

## Decision

- `--alone <app>` runs one app on its own port. It never looks for a hub and never needs one.
- The hub is the same program with every app switched on. There is no second code base.
- A program finds a neighbour by what it can do (`caps` in `app.json`), not by name or port.
- One program owns each camera; the others read that program's stream.

## Consequences

- A fix is made once and reaches the hub and every single app.
- A new app must work with no hub, and must say what it can do.
- Programs on one PC do not share a USB cable: the first to open it owns it.

Details: [standalone-apps.md](../architecture/standalone-apps.md).
