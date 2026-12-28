---
id: "16"
title: "Run the core parity corpus, benchmark core mode and hold RETRO-1"
priority: P0
status: pending
depends_on: ["G15"]
gate_out: G16
tz: ["§3 FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-04, NFR-09"]
scenarios: ["scenarios/16-core-parity-retro1.feature"]
contracts: ["docs/contracts/oracle.md", "docs/contracts/perf.md", "docs/contracts/rdd-artifacts.md"]
files: ["tests/parity/core/", "tests/perf/core_baseline.json"]
---

# 16 — Run the core parity corpus, benchmark core mode and hold RETRO-1

## Outcome

All core-mode golden fixtures pass headless without spawning Node, core benchmarks meet NFR-03 thresholds, and RETRO-1 records profiling and fixes any open finding.

## Subtasks

### 16.1 Core parity and performance checkpoint

- **Bad path -- Skipped fixture or missed core threshold passes.** Given a core fixture is skipped or a benchmark exceeds its threshold, when the core checkpoint runs, then the checkpoint exits 2 and lists the skipped fixture or missed metric; invariant: all mandatory core fixtures run and thresholds are enforced. `[TZ.md §3 FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-04, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the retrospective skips profiling or weakens a failing fixture, when the core parity and performance checkpoint check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-04, NFR-09]`
- **Happy path -- Core parity and core benchmark pass.** Given the complete core fixture set and bench corpus exist, when Blood runs parity and core benchmarks with no Node host, then all fixtures pass, pure-core check confirms no host spawn, and all core metrics meet thresholds. `[TZ.md §3 FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-04, NFR-09]`

### 16.2 RETRO-1 audit and fixes

- **Bad path -- Open retrospective finding remains.** Given a prior finding, regression or profiling gap is left open, when the retrospective gate runs, then the gate exits 2 and blocks task 17; invariant: no open finding survives a retrospective. `[TZ.md §3 FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-04, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the retrospective skips profiling or weakens a failing fixture, when the retro-1 audit and fixes check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-04, NFR-09]`
- **Happy path -- RETRO-1 clean with profiling evidence.** Given task 01..15 evidence, benchmark data and review notes exist, when the team profiles changed paths, fixes findings and rechecks, then the retro record lists findings, fixes, profiling before/after and no open items. `[TZ.md §3 FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-04, NFR-09]`

## Exit gate

Gate G16 opens when every scenario in `scenarios/16-core-parity-retro1.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
