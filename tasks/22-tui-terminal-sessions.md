---
id: "22"
title: "Implement fullscreen/terminal modes, clipboard and session picker UI"
priority: P0
status: pending
depends_on: ["G21"]
gate_out: G22
tz: ["§3 FR-10, FR-15, FR-16; §4 NFR-01, NFR-02"]
scenarios: ["scenarios/22-tui-terminal-sessions.feature"]
contracts: ["docs/contracts/tui.md", "docs/contracts/session-format.md"]
files: ["src/tui/terminal.blood", "src/tui/clipboard.blood", "src/tui/session_picker.blood", "tests/tui/terminal/"]
---

# 22 — Implement fullscreen/terminal modes, clipboard and session picker UI

## Outcome

Fullscreen and non-fullscreen terminal behavior, clipboard operations, session picker, resume and fork UI reproduce reference frames and state transitions.

## Subtasks

### 22.1 Fullscreen, non-fullscreen and terminal restore

- **Bad path -- Exit or crash leaves alt-screen or raw mode.** Given the UI exits, crashes or receives SIGTERM in fullscreen mode, when the terminal state test runs, then it exits 2 if alt-screen/raw mode is not restored or the escape sequence differs; invariant: terminal state is restored on every exit path. `[TZ.md §3 FR-10, FR-15, FR-16; §4 NFR-01, NFR-02]`
- **Bad path -- Shortcut rejected.** Given platform clipboard or paths are mocked only for Linux tests while claiming cross-platform parity, when the fullscreen, non-fullscreen and terminal restore check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10, FR-15, FR-16; §4 NFR-01, NFR-02]`
- **Happy path -- Fullscreen and terminal restore match reference.** Given a pseudo-terminal records enter/exit and crash sequences, when Blood enters and exits both modes, then escape sequences and final terminal state match the oracle. `[TZ.md §3 FR-10, FR-15, FR-16; §4 NFR-01, NFR-02]`

### 22.2 Clipboard and session picker resume/fork UI

- **Bad path -- Clipboard failure or missing session corrupts UI/session.** Given clipboard is unavailable or the session picker selects a missing/legacy session, when the session UI check runs, then it exits 2 if the diagnostic differs, the UI crashes or session files are mutated; invariant: clipboard errors degrade safely and session selection never corrupts data. `[TZ.md §3 FR-10, FR-15, FR-16; §4 NFR-01, NFR-02]`
- **Bad path -- Shortcut rejected.** Given platform clipboard or paths are mocked only for Linux tests while claiming cross-platform parity, when the clipboard and session picker resume/fork ui check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10, FR-15, FR-16; §4 NFR-01, NFR-02]`
- **Happy path -- Clipboard and session picker actions match.** Given pseudo-terminal and session fixtures are available, when Blood drives picker/resume/fork and clipboard actions, then frames, resulting session state and diagnostics match reference. `[TZ.md §3 FR-10, FR-15, FR-16; §4 NFR-01, NFR-02]`

## Exit gate

Gate G22 opens when every scenario in `scenarios/22-tui-terminal-sessions.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
