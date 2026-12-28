---
id: "31"
title: "Run full extension integration parity, extension-mode bench and RETRO-3"
priority: P0
status: pending
depends_on: ["G30"]
gate_out: G31
tz: ["§3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-07, NFR-09"]
scenarios: ["scenarios/31-extension-parity-retro3.feature"]
contracts: ["docs/contracts/extensions-bridge.md", "docs/contracts/perf.md", "docs/contracts/oracle.md"]
files: ["tests/e2e/extensions/", "tests/perf/extensions_baseline.json"]
---

# 31 — Run full extension integration parity, extension-mode bench and RETRO-3

## Outcome

All extension/package/MCP/codemode integration fixtures pass, extension-host mode stays within the 1.0x budget, pure core never spawns Node, and RETRO-3 is clean.

## Subtasks

### 31.1 Full extension integration parity

- **Bad path -- Any extension fixture diff, leak or unwanted host spawn.** Given an extension/package/MCP/codemode fixture fails, leaks a process or pure core spawns the host, when the integration parity gate runs, then it exits 2 naming the failing fixture or unwanted host spawn; invariant: extension integration matches reference and host lifecycle is clean. `[TZ.md §3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-07, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the extension benchmark measures an empty host or excludes startup cost, when the full extension integration parity check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-07, NFR-09]`
- **Happy path -- Full extension integration parity passes.** Given complete extension corpus and workload fixtures exist, when Blood runs all integration fixtures and checks process/fd state, then all fixtures pass, no orphan host/fd remains and pure mode spawns no Node. `[TZ.md §3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-07, NFR-09]`

### 31.2 Extension-mode benchmark and RETRO-3

- **Bad path -- Extension regression over budget or open retro finding.** Given extension-host workload exceeds 1.0x reference or a retro finding is open, when the extension bench/retro gate runs, then it exits 2 with the failing metric or open finding; invariant: extension-mode budget and retrospective closure block task 32. `[TZ.md §3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-07, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the extension benchmark measures an empty host or excludes startup cost, when the extension-mode benchmark and retro-3 check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-07, NFR-09]`
- **Happy path -- Extension-mode benchmark passes and RETRO-3 is clean.** Given extension workload fixtures and collected evidence exist, when bench runs same host/corpus and retro profiles changed paths, then metrics satisfy budget and the retro records fixes, profiles and no open items. `[TZ.md §3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-07, NFR-09]`

## Exit gate

Gate G31 opens when every scenario in `scenarios/31-extension-parity-retro3.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
