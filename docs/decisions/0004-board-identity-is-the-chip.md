# 0004. A board is known by its chip; the bus id is only an address

**Status:** Accepted (2026-11-21), written down on 2027-01-01.

## Context

An RS485 id is one byte (1..247), so ids repeat between cables and companies. One
board can also be reached by USB, RS485 and WiFi at the same time.

## Decision

- Identity is the chip (eFuse MAC). One chip is one row, with every route to it, also through another PC's hub.
- The id only has to be unique on one cable. The group separates companies.
- Duplicate ids are found by chip and moved to free ids.

## Consequences

- More than 247 boards means more cables, not longer ids.
- Data that must follow a board is keyed by chip, not by id or port.
- A board whose chip is not known yet is keyed by id, type and cable until it is.
- Known limit (found 2027-01-01, not fixed): one hub does not send another the chip
  or the cable (`/api/mine`), so two RS485 boards on different PCs with the same id
  and type can show as one row. A fix needs a two-hub test.
- Tested on a simulator and a host compile only, not on real boards.

Details and numbers: [scaling-ids.md](../architecture/scaling-ids.md).
