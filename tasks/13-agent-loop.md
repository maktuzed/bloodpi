---
id: "13"
title: "Implement the agent loop: turns, tool execution, steering, abort, retries and compaction triggers"
priority: P0
status: done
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

- `rm -rf .blood build && scripts/ci.sh && rm -rf .blood build && scripts/ci.sh && python3 tests/agent/check_agent_gate.py --check-fixtures && python3 tests/agent/check_agent_gate.py --selftest && python3 scripts/todo.py --root "$PWD" validate` | P0 WAVE-EXIT PASS twice on clean states: 18 checks passed (build-dev, build-release, blood-check, blood-lint, blood-test, mvp0-demo, oracle-verify, oracle-selftest, corpus-verify, judge-selftest, judge-reference, bench-validate, bench-selftest, contracts-check, contracts-review, contracts-tests, parity-tests, todo-validate); blood-check ok; blood-lint 0 findings; blood-test 63/63 passed including new agent loop test; deterministic report build/p0/ci-report.json sha256 37640a7d6380a38d81ae8d335455cf47701f61326238441371edbcaf7d9d0e4d identical on both clean passes; agent fixture check OK: 7 scenarios matched golden wire, events and state (multi_step_tool_loop, tool_error_loop, steering_follow_up, abort_during_tools, retry_then_success, overflow_compaction_retry, threshold_compaction) with loopback TLS mock provider verifying requests, events, messages, session entries, usage, compactionTriggers and retries against Pi 1.12.0 reference goldens; tool_error_loop compares terminal tool error and message sequence with golden session; agent gate selftest OK proving exit 2 forbidden shortcut for edited/extra/noncanonical goldens, fixtures, oracle provider fixture, hardcoded fixture tokens, missing markers/module, dangling tool calls, duplicate requests and missing terminal state; todo.py validate OK | Linux Nix Blood 0.0.26 offline toolchain; agent loop and compaction are library-level and not yet wired into CLI/RPC or built-in tools (tasks 14-15); custom tool stubs fixed/error/abort are test fixtures; abort scenario triggers between tool calls (AbortAfterText) and retry scenario triggers on HTTP 500 provider error, not a live cooperative mid-stream abort signal; fixtures use loopback TLS mock provider and no live network; reference goldens captured from pi-coding-agent 1.12.0 AgentSession with controlled empty system prompt to avoid host-specific prompt sections and normalized volatile timestamps/durations/thinking-level/streaming partial snapshots/system prompt; fixtures and goldens protected by tests/agent/fixtures/MANIFEST.sha256 and tests/agent/golden/MANIFEST.sha256 with oracle corpus provider fixture hash verified; gate writes /tmp/bloodpi-agent-{actual,log}-*.json diagnostics; retry classification patterns cover common provider errors and compaction file-ops summary supports read/write/edit tool names only

