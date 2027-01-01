# Department rule pack: RL, simulation (`nong-sim`, `rl-compare`), and GPU benchmarks

Read when working on `rl-compare`, `nong-sim`, `vram-plan`, training, or timing benchmarks.

- Before any trial/sweep: state hypothesis, fixed inputs, evaluation/time budget (default 3 rounds), and stop rule. In RL training that we run ourselves a gain < 2% ends that approach instead of starting another sweep (user 2027-01-01: the limit is for that only; everywhere else any real gain without a quality loss counts); reuse cached evidence and retain failures.
- One timing benchmark at a time through `.local/perf/BENCH_LOCK` in the main repo folder; run nothing heavy (GPU models, big downloads) while a QC gate runs.
- Protected data (user 2026-12-11): RL data, checkpoints, per-machine benchmarks, and experiment results are never deleted, cut down, or overwritten; only MOVE to D:/E: with checksums. Keep models and thesis files out of the public repo.
- Record every test, experiment, or measurement (raw numbers + setup + date + verdict + raw file links) in `docs/experiments/experiment-records.md`.
- Extra docs: `nong/main_python_set_nong/CLAUDE.md` and `docs/systems/rl-compare.md` / `docs/systems/nong-sim.md`.
