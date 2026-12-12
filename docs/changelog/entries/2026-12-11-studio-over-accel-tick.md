---
date: 2026-12-11
kind: new
prs: -
area: studio
title: Add per-motion over-acceleration tick in Nong Studio with soft rig and hard servo limits
---
Problem: Video-following motions exceeding the configured soft rig acceleration limit (e.g. Entaneer move 91 at 104.48%) had no per-motion opt-in or real-module safety distinction between soft rig assumptions and hard servo specs.
Method: Added per-motion over-acceleration tick in Nong Studio (`over_accel.js`, Sequence + Video UI, project/YAML persistence, 4-language Help) separating soft rig acceleration limits from servo speed spec, stating explicitly in UI and Help that servo acceleration is not measured, and requiring user-present confirmation on a real module ONLY when speed exceeds the servo spec (speed within spec needs no confirm when ticked; without the tick nothing changes).
Numbers: Verified by `check_over_accel` (sabotage-proven) and Entaneer candidate 91 Studio round-trip + full-song MuJoCo replay (see `docs/experiments/experiment-records.md`).
By: 2026-12-11 03:28 gemini - ported per-motion over-accel tick from task/rl-video-1203
