---
id: "40"
title: "WAVE-EXIT P4: final audit, acceptance and cutover"
priority: P0
status: pending
depends_on: ["G39"]
gate_out: G40
tz: ["§3 FR-01..FR-20; §4 NFR-01..NFR-12"]
scenarios: ["scenarios/40-wave-exit-final-cutover.feature"]
contracts: ["docs/contracts/rdd-artifacts.md", "docs/contracts/oracle.md", "docs/contracts/perf.md", "docs/contracts/cli.md", "docs/contracts/rpc.md", "docs/contracts/session-format.md", "docs/contracts/tools.md", "docs/contracts/providers.md", "docs/contracts/extensions-bridge.md", "docs/contracts/tui.md", "docs/contracts/security.md"]
files: ["docs/audit.md", "tests/acceptance/final/", "ledger.jsonl"]
---

# 40 — WAVE-EXIT P4: final audit, acceptance and cutover

## Outcome

The final audit compares the pinned card, every TZ requirement, scenario, constraint and tree node with observed results, verifies cutover/rollback and release evidence, and closes gate G40 only when clean.

## Subtasks

### 40.1 Card/TZ/scenario/constraint audit and full suite

- **Bad path -- Uncovered requirement or failing gate blocks acceptance.** Given a requirement, scenario, constraint or tree node is uncovered, skipped or mismatched, when the final audit runs the full oracle, gate and coverage matrix, then it exits 2 and reopens the owning task for every discrepancy; invariant: done is claimed only after every audit item is observed and clean. `[TZ.md §3 FR-01..FR-20; §4 NFR-01..NFR-12]`
- **Bad path -- Shortcut rejected.** Given the audit claims done without running commands or skips the final audit task, when the card/tz/scenario/constraint audit and full suite check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01..FR-20; §4 NFR-01..NFR-12]`
- **Happy path -- Final audit passes with full evidence.** Given all prior evidence, built candidate, oracle and bench harness exist, when the audit executes every gate and maps card/TZ/scenarios/tree to observed results, then docs/audit.md records zero discrepancies and all commands/results/limits. `[TZ.md §3 FR-01..FR-20; §4 NFR-01..NFR-12]`

### 40.2 Cutover, rollback verification and release evidence

- **Bad path -- Cutover unverified or rollback incomplete.** Given the release candidate is switched in and then rolled back on shared state, when the cutover/rollback check runs, then it exits 2 on incomplete rollback, data loss or missing release evidence; invariant: cutover is reversible and release evidence is complete. `[TZ.md §3 FR-01..FR-20; §4 NFR-01..NFR-12]`
- **Bad path -- Shortcut rejected.** Given the audit claims done without running commands or skips the final audit task, when the cutover, rollback verification and release evidence check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01..FR-20; §4 NFR-01..NFR-12]`
- **Happy path -- Cutover and rollback accepted, G40 opens.** Given signed-off release candidate and shared-state fixture exist, when the gate switches to bloodpi, checks functionality, rolls back to reference pi and records evidence, then both directions pass, all evidence is present and G40 opens the final release gate. `[TZ.md §3 FR-01..FR-20; §4 NFR-01..NFR-12]`

## Exit gate

Gate G40 opens when every scenario in `scenarios/40-wave-exit-final-cutover.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
