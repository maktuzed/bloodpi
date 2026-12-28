---
id: "18"
title: "Implement TUI primitives: screen buffer, raw input, differential renderer and resize"
priority: P0
status: pending
depends_on: ["G17"]
gate_out: G18
tz: ["§3 FR-10, FR-17; §4 NFR-01, NFR-02, NFR-03"]
scenarios: ["scenarios/18-tui-primitives.feature"]
contracts: ["docs/contracts/tui.md", "docs/contracts/perf.md"]
files: ["src/tui/screen.blood", "src/tui/input.blood", "src/tui/render.blood", "tests/tui/primitives/"]
---

# 18 — Implement TUI primitives: screen buffer, raw input, differential renderer and resize

## Outcome

The Blood TUI foundation parses terminal input, manages raw mode/EOF/resize, renders differential frames and handles Unicode cell widths with golden-frame parity.

## Subtasks

### 18.1 Terminal raw mode, input parsing and resize

- **Bad path -- Unknown escape or EOF leaves terminal raw.** Given an unknown escape sequence, EOF or resize arrives during a session, when the terminal primitive test runs, then it exits 2 if terminal state is not restored or input parsing diverges from the reference; invariant: terminal modes are always restored and input events match the contract. `[TZ.md §3 FR-10, FR-17; §4 NFR-01, NFR-02, NFR-03]`
- **Bad path -- Shortcut rejected.** Given the renderer prints a canned frame ignoring input, when the terminal raw mode, input parsing and resize check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10, FR-17; §4 NFR-01, NFR-02, NFR-03]`
- **Happy path -- Raw input and resize events match reference.** Given a pseudo-terminal fixture emits key sequences, escape codes and resizes, when Blood parses events and restores terminal state, then parsed events and terminal restore sequence match golden expectations. `[TZ.md §3 FR-10, FR-17; §4 NFR-01, NFR-02, NFR-03]`

### 18.2 Differential screen renderer and Unicode widths

- **Bad path -- Wide character or resize frame mismatch.** Given CJK/emoji, combining marks and mid-run resize occur in the frame stream, when the golden frame comparison runs, then it exits 2 and reports the first differing cell; invariant: differential rendering produces reference-identical cells with no stale cells. `[TZ.md §3 FR-10, FR-17; §4 NFR-01, NFR-02, NFR-03]`
- **Bad path -- Shortcut rejected.** Given the renderer prints a canned frame ignoring input, when the differential screen renderer and unicode widths check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10, FR-17; §4 NFR-01, NFR-02, NFR-03]`
- **Happy path -- Differential renderer matches reference frames.** Given fixed-size pseudo-terminal and golden cell snapshots exist, when Blood renders updates and compares normalized frames, then frames match golden snapshots and resize updates redraw completely. `[TZ.md §3 FR-10, FR-17; §4 NFR-01, NFR-02, NFR-03]`

## Exit gate

Gate G18 opens when every scenario in `scenarios/18-tui-primitives.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
