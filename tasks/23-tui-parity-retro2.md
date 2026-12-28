---
id: "23"
title: "Run TUI golden/scripted parity, frame timing benchmark and RETRO-2"
priority: P0
status: pending
depends_on: ["G22"]
gate_out: G23
tz: ["§3 FR-10, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09"]
scenarios: ["scenarios/23-tui-parity-retro2.feature"]
contracts: ["docs/contracts/tui.md", "docs/contracts/perf.md", "docs/contracts/rdd-artifacts.md"]
files: ["tests/tui/golden/", "tests/perf/tui_baseline.json"]
---

# 23 — Run TUI golden/scripted parity, frame timing benchmark and RETRO-2

## Outcome

Every scripted TUI scenario and golden frame passes, p95 frame time meets the threshold, and RETRO-2 records profiling and fixes any open finding.

## Subtasks

### 23.1 TUI golden and scripted parity

- **Bad path -- Any frame diff or skipped scripted scenario.** Given a scripted TUI scenario is skipped or a golden cell differs, when the TUI parity gate runs, then it exits 2 and reports the scenario and first diff; invariant: all scripted TUI flows run and match reference. `[TZ.md §3 FR-10, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the benchmark excludes slow interactions or normalizes away meaningful frame differences, when the tui golden and scripted parity check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09]`
- **Happy path -- TUI golden and scripted parity passes.** Given complete TUI golden corpus and scripted key sequences exist, when Blood runs all scripted flows in a pseudo-terminal, then all frames, final states and exit codes match the oracle. `[TZ.md §3 FR-10, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09]`

### 23.2 Frame timing benchmark and RETRO-2

- **Bad path -- p95 frame over budget or retrospective finding open.** Given p95 frame time exceeds the threshold or a retrospective finding remains open, when the TUI perf/retro gate runs, then it exits 2 and records the failing metric or open finding; invariant: TUI performance and retrospective closure block task 24. `[TZ.md §3 FR-10, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the benchmark excludes slow interactions or normalizes away meaningful frame differences, when the frame timing benchmark and retro-2 check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09]`
- **Happy path -- TUI p95 benchmark passes and RETRO-2 is clean.** Given TUI workloads and collected evidence exist, when the benchmark measures median/p95 on the same host and the retro profiles paths, then p95 meets threshold and the retro records fixes, profiles and no open items. `[TZ.md §3 FR-10, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09]`

## Exit gate

Gate G23 opens when every scenario in `scenarios/23-tui-parity-retro2.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
