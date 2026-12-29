---
id: "15"
title: "Implement the CLI, headless modes and JSONL RPC server"
priority: P0
status: done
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

- `rm -rf .blood build && scripts/ci.sh && rm -rf .blood build && scripts/ci.sh && python3 tests/cli/check_cli_gate.py --check-fixtures && python3 tests/cli/check_cli_gate.py --selftest && python3 tests/rpc/check_rpc_gate.py --check-fixtures && python3 tests/rpc/check_rpc_gate.py --selftest && python3 tests/agent/check_agent_gate.py --check-fixtures && python3 tests/providers/openai/check_provider_gate.py --check-fixtures && python3 tests/providers/anthropic_gemini/check_provider_gate.py --check-fixtures && python3 tests/tools/check_tools_gate.py --check-fixtures && python3 scripts/todo.py --root "$PWD" validate` | P0 WAVE-EXIT PASS twice on clean states: 18 checks passed (build-dev, build-release, blood-check, blood-lint, blood-test, mvp0-demo, oracle-verify, oracle-selftest, corpus-verify, judge-selftest, judge-reference, bench-validate, bench-selftest, contracts-check, contracts-review, contracts-tests, parity-tests, todo-validate); blood-check ok; blood-lint 0 findings; blood-test 73/73 passed including new CLI and RPC tests; deterministic report build/p0/ci-report.json sha256 37640a7d6380a38d81ae8d335455cf47701f61326238441371edbcaf7d9d0e4d identical on both clean passes; cli gate fixtures OK across 12 selected oracle fixtures (help, version invoked as pi, headless text/json, mcp list-empty, negative unknown-flag/session-id-conflict/unknown-provider, packages local-install, providers openai-completions, session basic, tools flow) with invalid CLI inputs exiting 1 and creating no session or config mutation; rpc gate fixtures OK against recorded golden transcript of 29 commands, 21 events, order and session side effects plus oracle rpc/state fixture; cli and rpc gate selftests OK proving exit 2 on forbidden shortcut source, tampered fixtures/goldens, missing markers/commands, out-of-order, missing terminal and uncorrelated RPC transcript violations; agent 7/7 scenarios, providers 16/16 and 19/19 scenarios, tools 75/75 cases gates pass; todo.py validate OK | Linux Nix Blood 0.0.26 offline toolchain; CLI/RPC implemented under src/cli and src/rpc with integration changes in main, agent_loop and openai provider; recorded RPC golden and manifest captured from frozen Pi 1.12.0 using loopback mock provider only; oracle fixtures and goldens untouched and hash-verified; codemode, extension and TUI fixtures remain for tasks 29, 26 and 18; no live network used
