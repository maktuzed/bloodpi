---
id: "36"
title: "Implement Linux, macOS and Windows platform adapters"
priority: P0
status: pending
depends_on: ["G35"]
gate_out: G36
tz: ["§3 FR-15, FR-10, FR-06; §4 NFR-01, NFR-02"]
scenarios: ["scenarios/36-platform-adapters.feature"]
contracts: ["docs/contracts/tui.md", "docs/contracts/tools.md", "docs/contracts/security.md"]
files: ["src/platform/", "tests/platform/"]
---

# 36 — Implement Linux, macOS and Windows platform adapters

## Outcome

Linux, macOS and Windows adapters for clipboard, terminal setup, shell selection, paths and process lifecycle match reference behavior on each supported platform.

## Subtasks

### 36.1 Clipboard, terminal, shell and path adapters

- **Bad path -- Platform command error or path mismatch.** Given each platform fixture exercises clipboard, terminal escapes, shell selection and paths, when the platform adapter check runs, then it exits 2 on wrong escape/command/path or leaked secret; invariant: platform behavior matches reference and failures degrade safely. `[TZ.md §3 FR-15, FR-10, FR-06; §4 NFR-01, NFR-02]`
- **Bad path -- Shortcut rejected.** Given Linux-only code paths are reported as cross-platform support, when the clipboard, terminal, shell and path adapters check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-15, FR-10, FR-06; §4 NFR-01, NFR-02]`
- **Happy path -- Platform adapters match reference fixtures.** Given recorded platform command/terminal fixtures exist per OS, when adapter layer runs against the fixtures, then commands, paths, escapes and fallback diagnostics match the oracle. `[TZ.md §3 FR-15, FR-10, FR-06; §4 NFR-01, NFR-02]`

### 36.2 Process/signal lifecycle and graceful fallback

- **Bad path -- Kill/shutdown leaves orphan or wrong exit.** Given a child process is interrupted, terminal closes or shutdown is requested, when the lifecycle check runs, then it exits 2 on orphan child, missing graceful restore or wrong exit code; invariant: every shutdown path reaps children and restores terminal state. `[TZ.md §3 FR-15, FR-10, FR-06; §4 NFR-01, NFR-02]`
- **Bad path -- Shortcut rejected.** Given Linux-only code paths are reported as cross-platform support, when the process/signal lifecycle and graceful fallback check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-15, FR-10, FR-06; §4 NFR-01, NFR-02]`
- **Happy path -- Lifecycle and graceful fallback match.** Given signal/shutdown fixtures and a child-process harness exist, when the platform layer runs shutdown scenarios, then child cleanup, terminal restore and exit status match the oracle. `[TZ.md §3 FR-15, FR-10, FR-06; §4 NFR-01, NFR-02]`

## Exit gate

Gate G36 opens when every scenario in `scenarios/36-platform-adapters.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
