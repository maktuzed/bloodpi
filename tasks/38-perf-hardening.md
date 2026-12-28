---
id: "38"
title: "Performance hardening: profiling, PGO/LTO release build and strict bench gate"
priority: P0
status: pending
depends_on: ["G37"]
gate_out: G38
tz: ["§3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09"]
scenarios: ["scenarios/38-perf-hardening.feature"]
contracts: ["docs/contracts/perf.md", "docs/contracts/oracle.md"]
files: ["scripts/bench_strict.py", "bench/strict/", "build/optimize/"]
---

# 38 — Performance hardening: profiling, PGO/LTO release build and strict bench gate

## Outcome

Hot paths are profiled and optimized until core-only metrics satisfy NFR-03, extension mode stays within 1.0x, the release build is reproducible and planted-slow checks exit 2.

## Subtasks

### 38.1 Profile hot paths and reach NFR-03 thresholds

- **Bad path -- Any core metric misses threshold or regresses.** Given the strict bench gate measures cold start, RSS, session load, TUI p95 and loop overhead, when the strict benchmark runs, then it exits 2 and reports the metric, measured value and threshold; invariant: every metric meets its budget with recorded before/after profiling evidence. `[TZ.md §3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the benchmark compares cached output or tweaks thresholds to pass, when the profile hot paths and reach nfr-03 thresholds check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09]`
- **Happy path -- Core metrics satisfy NFR-03.** Given release candidate binary and strict benchmark corpus exist, when the gate measures reference vs candidate on the same host, then median measurements meet all thresholds and profiling deltas are recorded. `[TZ.md §3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09]`

### 38.2 Release PGO/LTO build, reproducibility and planted-slow self-test

- **Bad path -- Build non-reproducible or planted-slow passes.** Given the release build is repeated or a planted-slow candidate is benchmarked, when the release/bench self-test runs, then it exits 2 on build hash mismatch, planted-slow pass or missing threshold check; invariant: release builds are reproducible and the gate cannot pass a slowed binary. `[TZ.md §3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the benchmark compares cached output or tweaks thresholds to pass, when the release pgo/lto build, reproducibility and planted-slow self-test check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09]`
- **Happy path -- Reproducible release build and planted-slow rejection pass.** Given two clean release builds and a planted-slow binary exist, when both builds are hashed and the gate runs normal/planted modes, then hashes match, normal exits 0 and planted-slow exits 2 with the failing metric. `[TZ.md §3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09]`

## Exit gate

Gate G38 opens when every scenario in `scenarios/38-perf-hardening.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
