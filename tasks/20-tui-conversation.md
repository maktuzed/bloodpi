---
id: "20"
title: "Implement conversation rendering: markdown, highlight, diff, tool output and thinking"
priority: P0
status: pending
depends_on: ["G19"]
gate_out: G20
tz: ["§3 FR-10; §4 NFR-01, NFR-02, NFR-03"]
scenarios: ["scenarios/20-tui-conversation.feature"]
contracts: ["docs/contracts/tui.md"]
files: ["src/tui/markdown.blood", "src/tui/conversation.blood", "src/tui/diff.blood", "tests/tui/render/"]
---

# 20 — Implement conversation rendering: markdown, highlight, diff, tool output and thinking

## Outcome

Conversation rendering reproduces reference markdown, syntax highlighting, diffs, tool outputs, thinking blocks and status/usage rendering across themes and widths.

## Subtasks

### 20.1 Markdown, code highlighting and theme colors

- **Bad path -- Malformed markdown or ANSI mismatch.** Given markdown with nested code, Unicode, malformed fences and a theme is rendered, when the conversation golden diff runs, then it exits 2 and reports the first mismatched cell or ANSI attribute; invariant: malformed markdown and theme rendering never crash and match reference frames. `[TZ.md §3 FR-10; §4 NFR-01, NFR-02, NFR-03]`
- **Bad path -- Shortcut rejected.** Given rendering fixtures return precomputed literal frames, when the markdown, code highlighting and theme colors check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10; §4 NFR-01, NFR-02, NFR-03]`
- **Happy path -- Markdown and highlighting frames match.** Given markdown fixtures at fixed width and theme exist, when Blood renders the messages to a frame, then cell/ANSI output matches the golden frame. `[TZ.md §3 FR-10; §4 NFR-01, NFR-02, NFR-03]`

### 20.2 Diff, tool output, thinking and status rendering

- **Bad path -- Large tool output or diff renders incorrectly.** Given a truncated large tool output, diff hunk, thinking block and usage meter are rendered, when the rendering check runs, then it exits 2 on truncation, overflow, missing styling or incorrect status fields; invariant: large outputs and status blocks preserve reference layout and truncation. `[TZ.md §3 FR-10; §4 NFR-01, NFR-02, NFR-03]`
- **Bad path -- Shortcut rejected.** Given rendering fixtures return precomputed literal frames, when the diff, tool output, thinking and status rendering check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10; §4 NFR-01, NFR-02, NFR-03]`
- **Happy path -- Diff, tool, thinking and status frames match.** Given fixtures for diffs, large tool results, thinking and usage exist, when Blood renders each block, then frames and truncation markers match the oracle. `[TZ.md §3 FR-10; §4 NFR-01, NFR-02, NFR-03]`

## Exit gate

Gate G20 opens when every scenario in `scenarios/20-tui-conversation.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
