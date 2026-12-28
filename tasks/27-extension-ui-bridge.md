---
id: "27"
title: "Implement custom extension UI rendering and extension UI RPC"
priority: P0
status: pending
depends_on: ["G26"]
gate_out: G27
tz: ["§3 FR-11, FR-10, FR-03; §4 NFR-01, NFR-02, NFR-07"]
scenarios: ["scenarios/27-extension-ui-bridge.feature"]
contracts: ["docs/contracts/extensions-bridge.md", "docs/contracts/tui.md", "docs/contracts/rpc.md"]
files: ["host/ui_bridge.blood", "src/tui/extension_ui.blood", "tests/extensions/ui/"]
---

# 27 — Implement custom extension UI rendering and extension UI RPC

## Outcome

Custom extension TUI components render through the host bridge into Blood TUI with reference-identical frames and input, and extension UI RPC commands/events follow the protocol.

## Subtasks

### 27.1 Custom TUI component rendering and input

- **Bad path -- Component frame or input diverges.** Given an unmodified extension renders a custom component and receives key/selection input, when the extension UI golden test runs, then it exits 2 on frame diff or missing input delivery; invariant: extension UI components match reference frames and input semantics. `[TZ.md §3 FR-11, FR-10, FR-03; §4 NFR-01, NFR-02, NFR-07]`
- **Bad path -- Shortcut rejected.** Given TUI directly renders a static placeholder instead of the host component, when the custom tui component rendering and input check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-11, FR-10, FR-03; §4 NFR-01, NFR-02, NFR-07]`
- **Happy path -- Custom extension UI frames and input match.** Given an unmodified upstream/example UI extension and scripted keys exist, when Blood renders through the host bridge and compares frames, then every golden frame and resulting extension state matches the oracle. `[TZ.md §3 FR-11, FR-10, FR-03; §4 NFR-01, NFR-02, NFR-07]`

### 27.2 Extension UI RPC commands/events and modal lifecycle

- **Bad path -- UI RPC order, cancel or modal cleanup mismatch.** Given extension UI RPC requests, responses, cancellations and modal close events are scripted, when the UI RPC transcript check runs, then it exits 2 on ordering, correlation, cancellation or leaked modal state; invariant: UI RPC matches reference protocol and cleans up modal state. `[TZ.md §3 FR-11, FR-10, FR-03; §4 NFR-01, NFR-02, NFR-07]`
- **Bad path -- Shortcut rejected.** Given TUI directly renders a static placeholder instead of the host component, when the extension ui rpc commands/events and modal lifecycle check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-11, FR-10, FR-03; §4 NFR-01, NFR-02, NFR-07]`
- **Happy path -- Extension UI RPC transcripts match.** Given recorded UI RPC transcripts and a mock extension exist, when the bridge and core replay the dialog lifecycle, then events, ids, cancellations and final UI state match the oracle. `[TZ.md §3 FR-11, FR-10, FR-03; §4 NFR-01, NFR-02, NFR-07]`

## Exit gate

Gate G27 opens when every scenario in `scenarios/27-extension-ui-bridge.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
