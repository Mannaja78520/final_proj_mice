# 0003. Every app works alone and together, from one code base

**Status:** Accepted (user, 2026-11-23), written down on 2027-01-01.

## Context

Somebody may open only the face app, or only Voice, with no hub. When other MICE
programs run, they should still help each other.

## Decision

- `--alone <app>` runs one app on its own port. It needs no hub; when one runs on the PC, the app links back to it.
- The hub is the same program with every app switched on. There is no second code base.
- A program asks a configured address first while it answers; else it looks a neighbour up by what it can do (`caps` in `app.json`) or which app it is.
- One program owns each camera; the others read that program's stream when it offers one, else they are told the camera is busy.

## Consequences

- A fix is made once and reaches the hub and every single app.
- A new app must work with no hub, and must say what it can do.
- Programs on one PC do not share a USB cable: the first to open it owns it.

Details: [standalone-apps.md](../architecture/standalone-apps.md).
