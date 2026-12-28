---
id: "32"
title: "WAVE-EXIT P3: prove drop-in MVP-3 with unmodified pi-kit, MCP and codemode"
priority: P0
status: pending
depends_on: ["G31"]
gate_out: G32
tz: ["§3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-07, NFR-09"]
scenarios: ["scenarios/32-wave-exit-mvp3.feature"]
contracts: ["docs/contracts/extensions-bridge.md", "docs/contracts/oracle.md", "docs/contracts/perf.md"]
files: ["docs/acceptance/mvp3.md", "tests/e2e/mvp3/"]
---

# 32 — WAVE-EXIT P3: prove drop-in MVP-3 with unmodified pi-kit, MCP and codemode

## Outcome

Blood is a drop-in replacement with unmodified pi-kit, packages, MCP and codemode across headless/TUI modes, and gate G32 opens for the final parity stage.

## Subtasks

### 32.1 Drop-in end-to-end with unmodified pi-kit, MCP and codemode

- **Bad path -- Any session/command/tool/UI diff or extension edit needed.** Given an end-to-end flow uses pi-kit/MCP/codemode with a diff, missing event or modified extension, when WAVE-EXIT P3 runs, then it exits 2 and reopens affected tasks; invariant: MVP-3 covers unmodified compatibility across all supported modes. `[TZ.md §3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-07, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the gate uses modified pi-kit or the reference binary, when the drop-in end-to-end with unmodified pi-kit, mcp and codemode check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-07, NFR-09]`
- **Happy path -- Drop-in MVP-3 end-to-end passes.** Given frozen pi-kit, package/MCP fixtures and scripted sessions exist, when the gate runs full e2e in core-only and extension modes, then all fixtures, frames, transcripts and benchmarks pass with evidence recorded. `[TZ.md §3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-07, NFR-09]`

### 32.2 Stage gate evidence and owner demo

- **Bad path -- Missing evidence or broken rollback.** Given stage evidence is incomplete or shared-state rollback fails, when the stage exit check runs, then it exits 2 and blocks P4; invariant: stage exit requires complete evidence and untouched user data. `[TZ.md §3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-07, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the gate uses modified pi-kit or the reference binary, when the stage gate evidence and owner demo check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-07, NFR-09]`
- **Happy path -- G32 opens with MVP-3 demo and evidence.** Given all P3 evidence and a shared-state temp fixture exist, when the gate records demo output and opens G32, then acceptance evidence lists command/result/limits and P4 becomes ready. `[TZ.md §3 FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; §4 NFR-01, NFR-02, NFR-03, NFR-07, NFR-09]`

## Exit gate

Gate G32 opens when every scenario in `scenarios/32-wave-exit-mvp3.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
