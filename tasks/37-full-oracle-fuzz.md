---
id: "37"
title: "Run the full oracle corpus, fuzz and negative/long-run suite"
priority: P0
status: pending
depends_on: ["G36"]
gate_out: G37
tz: ["§3 FR-20, FR-18, FR-19; §4 NFR-01, NFR-04, NFR-07, NFR-09"]
scenarios: ["scenarios/37-full-oracle-fuzz.feature"]
contracts: ["docs/contracts/oracle.md", "docs/contracts/security.md"]
files: ["tests/oracle/full/", "tests/fuzz/"]
---

# 37 — Run the full oracle corpus, fuzz and negative/long-run suite

## Outcome

The complete frozen corpus plus fuzzed malformed inputs, negative cases, failure injection and long-run soak passes with bounded resources and zero skipped mandatory fixtures.

## Subtasks

### 37.1 Full corpus and malformed/fuzz inputs

- **Bad path -- Any skip/fail or crash on malformed input.** Given the full fixture manifest is run including fuzz/negative cases, when the full oracle gate runs, then it exits 2 on skipped/failed fixture, crash, hang or leaked secret; invariant: every mandatory fixture runs and malformed input fails safely. `[TZ.md §3 FR-20, FR-18, FR-19; §4 NFR-01, NFR-04, NFR-07, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the corpus filters out failing fixtures, when the full corpus and malformed/fuzz inputs check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-20, FR-18, FR-19; §4 NFR-01, NFR-04, NFR-07, NFR-09]`
- **Happy path -- Full oracle and fuzz suite passes.** Given complete manifest and fuzz inputs are present, when Blood runs the full suite and compares outputs, then all fixtures pass, fuzz inputs return structured errors and no canary leaks. `[TZ.md §3 FR-20, FR-18, FR-19; §4 NFR-01, NFR-04, NFR-07, NFR-09]`

### 37.2 Long-run soak, failure injection and resource bounds

- **Bad path -- FD/thread/memory leak or orphan process.** Given a soak workload runs repeated sessions and injected host/provider failures, when the soak/resource check runs, then it exits 2 on unbounded fds/threads/RSS, orphan process or degraded latency; invariant: resources stay bounded and shutdown leaves no orphans. `[TZ.md §3 FR-20, FR-18, FR-19; §4 NFR-01, NFR-04, NFR-07, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the corpus filters out failing fixtures, when the long-run soak, failure injection and resource bounds check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-20, FR-18, FR-19; §4 NFR-01, NFR-04, NFR-07, NFR-09]`
- **Happy path -- Soak and resource checks pass.** Given soak workload, host-failure injector and resource probes exist, when the suite runs the soak and inspects process/fd/memory metrics, then all probes stay within bounds, no orphan remains and results match the contract. `[TZ.md §3 FR-20, FR-18, FR-19; §4 NFR-01, NFR-04, NFR-07, NFR-09]`

## Exit gate

Gate G37 opens when every scenario in `scenarios/37-full-oracle-fuzz.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
