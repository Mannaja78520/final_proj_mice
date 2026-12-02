---
date: 2026-12-01
kind: improved
prs: -
area: hub
title: Prize games say themselves where their result and player name are: a new or changed All-Jao game needs no edit in the hub
---
Problem: the hub kept a line per game (where its result is) and guessed which wheel slices give nothing, and the memory game had no player name.
Method: the game now serves its own list (games.json at /api/games: result path, name box or field, no-prize ids); the hub reads it and falls back to its own lines; the memory game got a name box. Made on the friend's branch mice-hub-fields with the user's permission (2026-12-01).
Numbers: fakes only (check_game_prize in a real browser; the game's 28 own tests pass); not tried with the real game on the PC yet.
