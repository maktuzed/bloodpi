---
id: "24"
title: "WAVE-EXIT P2: prove interactive TUI MVP-2 end to end"
priority: P0
status: pending
depends_on: ["G23"]
gate_out: G24
tz: ["§3 FR-10, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09"]
scenarios: ["scenarios/24-wave-exit-mvp2.feature"]
contracts: ["docs/contracts/tui.md", "docs/contracts/perf.md", "docs/contracts/oracle.md"]
files: ["docs/acceptance/mvp2.md", "tests/e2e/mvp2/"]
---

# 24 — WAVE-EXIT P2: prove interactive TUI MVP-2 end to end

## Outcome

Interactive bloodpi is usable as a reference-equivalent TUI, passes end-to-end golden/scripted flows and frame budgets in pure-Blood mode, and opens gate G24.

## Subtasks

### 24.1 Interactive end-to-end flows and benchmarks

- **Bad path -- Interactive flow fails or pure mode spawns Node.** Given an end-to-end TUI flow fails, a frame budget misses or Node is spawned in pure mode, when WAVE-EXIT P2 runs, then it exits 2 naming the failure and reopens affected tasks; invariant: interactive MVP-2 runs entirely on Blood with parity frames and budgets. `[TZ.md §3 FR-10, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the demo uses the reference pi binary instead of bloodpi, when the interactive end-to-end flows and benchmarks check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09]`
- **Happy path -- Interactive MVP-2 e2e passes.** Given built candidate, complete TUI flows and bench fixtures exist, when the gate runs headless startup into TUI, editing, sessions and rendering, then all golden flows, restore checks and benchmarks pass and evidence is recorded. `[TZ.md §3 FR-10, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09]`

### 24.2 Stage gate evidence and owner demo

- **Bad path -- Missing stage evidence or unrestored terminal.** Given evidence is incomplete or the terminal remains in raw/alt-screen after the demo, when the stage exit check runs, then it exits 2 and blocks the stage; invariant: stage exit requires clean evidence and restored terminal state. `[TZ.md §3 FR-10, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the demo uses the reference pi binary instead of bloodpi, when the stage gate evidence and owner demo check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09]`
- **Happy path -- G24 opens with MVP-2 demo and evidence.** Given all P2 evidence and a pseudo-terminal harness exist, when the gate records the demo transcript and opens G24, then acceptance evidence has command/result/limits and P3 becomes ready. `[TZ.md §3 FR-10, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-09]`

## Exit gate

Gate G24 opens when every scenario in `scenarios/24-wave-exit-mvp2.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
