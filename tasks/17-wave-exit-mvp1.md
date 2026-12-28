---
id: "17"
title: "WAVE-EXIT P1: prove headless MVP-1 end to end"
priority: P0
status: pending
depends_on: ["G16"]
gate_out: G17
tz: ["§3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09"]
scenarios: ["scenarios/17-wave-exit-mvp1.feature"]
contracts: ["docs/contracts/cli.md", "docs/contracts/rpc.md", "docs/contracts/session-format.md", "docs/contracts/tools.md", "docs/contracts/providers.md", "docs/contracts/oracle.md", "docs/contracts/perf.md"]
files: ["docs/acceptance/mvp1.md", "tests/e2e/mvp1/"]
---

# 17 — WAVE-EXIT P1: prove headless MVP-1 end to end

## Outcome

Headless bloodpi is a usable replacement for reference pi in pure-Blood mode: CLI, RPC, sessions, tools, core providers and agent loop pass end-to-end and core benchmarks, closing gate G17.

## Subtasks

### 17.1 Headless end-to-end scenarios and benchmarks

- **Bad path -- Any headless fixture fails or Node host is spawned.** Given an end-to-end headless scenario fails, a golden is skipped or the pure mode spawns Node, when WAVE-EXIT P1 runs, then it exits 2 naming the failing scenario or host spawn; invariant: headless MVP-1 covers every core fixture in pure-Blood mode. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the gate passes on a subset or pre-recorded output, when the headless end-to-end scenarios and benchmarks check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09]`
- **Happy path -- Headless MVP-1 end-to-end passes.** Given built candidate, full P1 corpus and recorded core provider fixtures are ready, when the gate runs CLI/RPC/session/tool/provider e2e and core benchmarks, then all fixtures and benchmarks pass without Node; evidence is recorded. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09]`

### 17.2 Stage gate evidence and owner demo

- **Bad path -- Missing evidence or corrupted rollback data.** Given stage evidence is absent or a shared session was mutated in place, when the stage exit check runs, then it exits 2 and reopens affected tasks; invariant: stage exit is evidence-backed and leaves user data unchanged. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the gate passes on a subset or pre-recorded output, when the stage gate evidence and owner demo check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09]`
- **Happy path -- G17 opens with MVP-1 demo and evidence.** Given all P1 evidence and a temp shared-state fixture exist, when the gate writes the demo transcript and opens G17, then the acceptance record lists commands, observed results and limits, and P2 becomes ready. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09]`

## Exit gate

Gate G17 opens when every scenario in `scenarios/17-wave-exit-mvp1.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
