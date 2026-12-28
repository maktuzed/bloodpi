---
id: "11"
title: "Implement OpenAI Chat Completions and Responses provider transports"
priority: P0
status: done
depends_on: ["G10"]
gate_out: G11
tz: ["§3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06"]
scenarios: ["scenarios/11-providers-openai.feature"]
contracts: ["docs/contracts/providers.md", "docs/contracts/security.md"]
files: ["src/providers/openai.blood", "src/providers/openai_responses.blood", "tests/providers/openai/"]
---

# 11 — Implement OpenAI Chat Completions and Responses provider transports

## Outcome

OpenAI Chat Completions and Responses are decoded from real HTTP/SSE fixtures for streaming text, reasoning, tool calls, images, usage and error responses, matching recorded wire traffic.

## Subtasks

### 11.1 Chat Completions streaming, tool calls and errors

- **Bad path -- Malformed SSE or API error maps wrong.** Given a recorded stream is truncated, malformed, returns 401/429 or has fragmented tool-call deltas, when the OpenAI Chat fixture check runs, then it exits 2 with the expected error or tool-call mismatch; invariant: wire errors and fragmented deltas map to the reference event stream. `[TZ.md §3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06]`
- **Bad path -- Shortcut rejected.** Given a provider response is hardcoded or replayed directly instead of decoded from the protocol stream, when the chat completions streaming, tool calls and errors check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06]`
- **Happy path -- Chat Completions wire fixtures pass.** Given mock provider replays recorded requests and SSE responses, when Blood sends the recorded request and consumes the stream, then the recorded request and emitted events match the golden fixture. `[TZ.md §3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06]`

### 11.2 Responses streaming, reasoning and usage

- **Bad path -- Responses reasoning or usage is lost.** Given the recorded Responses stream includes reasoning, tool calls and usage fields, when the Responses fixture check runs, then it exits 2 and names the missing event or usage field; invariant: reasoning, tool calls and usage are preserved exactly. `[TZ.md §3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06]`
- **Bad path -- Shortcut rejected.** Given a provider response is hardcoded or replayed directly instead of decoded from the protocol stream, when the responses streaming, reasoning and usage check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06]`
- **Happy path -- Responses wire fixtures pass.** Given the Responses mock provider and golden event list exist, when Blood consumes the Responses stream, then request normalization, events and usage match the golden output. `[TZ.md §3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06]`

## Exit gate

Gate G11 opens when every scenario in `scenarios/11-providers-openai.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

- `rm -rf .blood build && scripts/ci.sh && rm -rf .blood build && scripts/ci.sh && python3 tests/providers/openai/check_provider_gate.py --check-fixtures && python3 scripts/todo.py validate` | P0 WAVE-EXIT PASS twice on clean states: 18 checks passed (build-dev, build-release, blood-check, blood-lint, blood-test, mvp0-demo, oracle-verify, oracle-selftest, corpus-verify, judge-selftest, judge-reference, bench-validate, bench-selftest, contracts-check, contracts-review, contracts-tests, parity-tests, todo-validate); blood-check ok; blood-lint 0 findings; blood-test 59/59 passed (3 OpenAI provider tests plus core config/session/jsonl/http/sse/tls/json/fs/process/log/util and POC tests); deterministic report build/p0/ci-report.json sha256 37640a7d6380a38d81ae8d335455cf47701f61326238441371edbcaf7d9d0e4d identical on both clean passes; provider fixture check OK 16 scenarios matched golden wire and events: 9 Chat Completions scenarios (chat_text_image, chat_reasoning_tools, chat_history_tool_result_image, chat_error_http_401, chat_error_content_filter, chat_malformed_sse, chat_missing_finish, chat_bad_tool_arguments, chat_truncated_tool_call) and 7 Responses scenarios (responses_text_image_usage, responses_reasoning_tools, responses_error_http_429, responses_stream_error_event, responses_missing_terminal, responses_unfinished_tool_call, responses_incomplete_length) where loopback TLS mock validates exact method/path/headers/body and replays chunked SSE while Blood emits golden-identical message/events/usage/cost/stopReason/rawStopReason/responseId/errorMessage; python3 tests/providers/openai/check_provider_gate.py prints provider gate OK and --selftest prints provider gate selftest OK proving exit 2 forbidden shortcut for edited, extra or noncanonical goldens, fixtures, oracle provider fixture, hardcoded fixture data, replay fs access, missing protocol markers or missing module; planted mutations 27/27 caught: 15 source mutants (malformed SSE, 401 error, fragmented tool delta, bad tool argument detail, content_filter, missing finish, reasoning dropped, Responses reasoning/cached usage fields, reasoning summary wire body, stream error event, missing terminal, unfinished tool call, incomplete length mapping, text delta) and 8 gate tamper cases (golden edited/extra, fixture, oracle, hardcoded fixture token, fs replay, missing marker/module), baseline fixture checks and clean gate/selftest; todo.py validate OK | Linux Nix Blood 0.0.25 offline toolchain; OpenAI Chat Completions and Responses modules are library-level and not yet wired into CLI/RPC (tasks 12-15); reference goldens and fixtures captured from pi-ai 1.12.0 via capture_reference.mjs, untouched and protected by tests/providers/openai/golden/MANIFEST.sha256 and tests/providers/openai/fixtures/MANIFEST.sha256 with oracle corpus provider fixture hash verified; no live network used, loopback TLS mock and openssl CLI transport only; tests write /tmp/bloodpi-openai-{actual,log}-*.json for gate --check-fixtures diff diagnostics; retries/OAuth/subscriptions/custom base URLs/headers remain tasks 33-34; needless clone and other lint findings removed to reach blood-lint 0 findings
