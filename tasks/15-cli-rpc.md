---
id: "15"
title: "Implement the CLI, headless modes and JSONL RPC server"
priority: P0
status: pending
depends_on: ["G14"]
gate_out: G15
tz: ["§3 FR-02, FR-03, FR-05; §4 NFR-01, NFR-02, NFR-06"]
scenarios: ["scenarios/15-cli-rpc.feature"]
contracts: ["docs/contracts/cli.md", "docs/contracts/rpc.md", "docs/contracts/security.md"]
files: ["src/cli/", "src/rpc/", "tests/cli/", "tests/rpc/"]
---

# 15 — Implement the CLI, headless modes and JSONL RPC server

## Outcome

The Blood binary exposes reference-compatible CLI flags, headless `-p`/`--mode json` streams and a JSONL RPC server covering commands, events, correlation, errors and abort.

## Subtasks

### 15.1 CLI flags, streams and exit codes

- **Bad path -- Unknown flag or conflicting mode still creates a session.** Given invalid flags, missing values or conflicting modes are passed, when the CLI parity check runs, then the process exits 2 with the reference diagnostic and creates no session file; invariant: invalid CLI input never mutates session or config state. `[TZ.md §3 FR-02, FR-03, FR-05; §4 NFR-01, NFR-02, NFR-06]`
- **Bad path -- Shortcut rejected.** Given the RPC mock server returns fixed events regardless of commands, when the cli flags, streams and exit codes check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-02, FR-03, FR-05; §4 NFR-01, NFR-02, NFR-06]`
- **Happy path -- CLI headless fixtures match reference.** Given recorded CLI fixtures with flags, stdin, stdout/stderr checks exist, when Blood runs each CLI invocation, then stdout, stderr, exit code and produced session file match the oracle. `[TZ.md §3 FR-02, FR-03, FR-05; §4 NFR-01, NFR-02, NFR-06]`

### 15.2 RPC commands, events, ids, abort and errors

- **Bad path -- Out-of-order or uncorrelated RPC events.** Given a command stream mixes prompt, abort and session queries with invalid payloads, when the RPC transcript check runs, then it exits 2 on uncorrelated ids, order violations, crashes or missing terminal events; invariant: RPC stream is ordered, correlated and every command reaches a terminal state. `[TZ.md §3 FR-02, FR-03, FR-05; §4 NFR-01, NFR-02, NFR-06]`
- **Bad path -- Shortcut rejected.** Given the RPC mock server returns fixed events regardless of commands, when the rpc commands, events, ids, abort and errors check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-02, FR-03, FR-05; §4 NFR-01, NFR-02, NFR-06]`
- **Happy path -- RPC transcript fixtures match reference.** Given recorded RPC command/event transcripts and a mock provider exist, when Blood replays commands over stdio RPC, then events, ids, error objects and session side effects match the golden transcript. `[TZ.md §3 FR-02, FR-03, FR-05; §4 NFR-01, NFR-02, NFR-06]`

## Exit gate

Gate G15 opens when every scenario in `scenarios/15-cli-rpc.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
