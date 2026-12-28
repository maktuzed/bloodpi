---
id: "13"
title: "Implement the agent loop: turns, tool execution, steering, abort, retries and compaction triggers"
priority: P0
status: pending
depends_on: ["G12"]
gate_out: G13
tz: ["§3 FR-05, FR-18; §4 NFR-01, NFR-02, NFR-05"]
scenarios: ["scenarios/13-agent-loop.feature"]
contracts: ["docs/contracts/session-format.md", "docs/contracts/providers.md", "docs/contracts/tools.md"]
files: ["src/core/agent_loop.blood", "src/core/compaction.blood", "tests/agent/"]
---

# 13 — Implement the agent loop: turns, tool execution, steering, abort, retries and compaction triggers

## Outcome

The Blood agent loop reproduces reference turn lifecycle, streaming events, tool execution, steering/follow-up, abort, retry, error and compaction-trigger behavior against recorded provider fixtures.

## Subtasks

### 13.1 Turn lifecycle and tool execution loop

- **Bad path -- Tool error corrupts or hangs the turn.** Given a mocked provider returns a tool call whose tool fails, times out or returns an error, when the agent-loop fixture check runs, then it exits 2 and compares the terminal error and message sequence with the golden session; invariant: every turn has a complete ordered event/message sequence and no dangling tool call. `[TZ.md §3 FR-05, FR-18; §4 NFR-01, NFR-02, NFR-05]`
- **Bad path -- Shortcut rejected.** Given the loop bypasses provider/session state through a mock shortcut, when the turn lifecycle and tool execution loop check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-05, FR-18; §4 NFR-01, NFR-02, NFR-05]`
- **Happy path -- Turn and tool loop match reference events.** Given a recorded multi-step tool loop fixture is available, when Blood runs the loop against the mock provider and tool, then event order, tool results and session entries match the oracle. `[TZ.md §3 FR-05, FR-18; §4 NFR-01, NFR-02, NFR-05]`

### 13.2 Steering, follow-up, abort, retry and compaction trigger

- **Bad path -- Abort during stream leaves dangling tool call.** Given an abort or retry is triggered while streaming or between tool calls, when the loop edge check runs, then it exits 2 on dangling calls, duplicate requests or missing terminal state; invariant: abort and retry always terminate cleanly and record reference-identical state. `[TZ.md §3 FR-05, FR-18; §4 NFR-01, NFR-02, NFR-05]`
- **Bad path -- Shortcut rejected.** Given the loop bypasses provider/session state through a mock shortcut, when the steering, follow-up, abort, retry and compaction trigger check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-05, FR-18; §4 NFR-01, NFR-02, NFR-05]`
- **Happy path -- Steering, abort, retry and compaction triggers match.** Given fixtures cover steer/follow-up, abort timing, retry and context overflow, when Blood executes each edge fixture, then events, usage and compaction trigger points match the golden output. `[TZ.md §3 FR-05, FR-18; §4 NFR-01, NFR-02, NFR-05]`

## Exit gate

Gate G13 opens when every scenario in `scenarios/13-agent-loop.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
