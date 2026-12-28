---
id: "12"
title: "Implement Anthropic Messages and Gemini provider transports"
priority: P0
status: done
depends_on: ["G11"]
gate_out: G12
tz: ["§3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06"]
scenarios: ["scenarios/12-providers-anthropic-gemini.feature"]
contracts: ["docs/contracts/providers.md", "docs/contracts/security.md"]
files: ["src/providers/anthropic.blood", "src/providers/gemini.blood", "tests/providers/anthropic_gemini/"]
---

# 12 — Implement Anthropic Messages and Gemini provider transports

## Outcome

Anthropic Messages and Gemini transports decode streaming text, tool use, images, reasoning and error responses from recorded wire fixtures with reference-compatible request/event shapes.

## Subtasks

### 12.1 Anthropic Messages streaming and tool use

- **Bad path -- Anthropic stream/tool/image mismatch.** Given a recorded Anthropic fixture contains tool_use deltas, images or an API error, when the Anthropic fixture check runs, then it exits 2 and reports the mismatched event or error class; invariant: Anthropic tool calls, images and errors match wire fixtures. `[TZ.md §3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06]`
- **Bad path -- Shortcut rejected.** Given the provider driver hardcodes fixture outputs or skips stream decoding, when the anthropic messages streaming and tool use check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06]`
- **Happy path -- Anthropic fixtures pass.** Given recorded request and SSE streams are configured on a mock server, when Blood consumes the Anthropic stream, then the emitted events, usage and request match the golden fixture. `[TZ.md §3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06]`

### 12.2 Gemini streaming, function calls and errors

- **Bad path -- Gemini function call or usage mismatch.** Given a recorded Gemini stream contains functionCall deltas, usage or an error status, when the Gemini fixture check runs, then it exits 2 and names the missing or malformed field; invariant: Gemini tool calls, usage and error mapping match reference. `[TZ.md §3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06]`
- **Bad path -- Shortcut rejected.** Given the provider driver hardcodes fixture outputs or skips stream decoding, when the gemini streaming, function calls and errors check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06]`
- **Happy path -- Gemini fixtures pass.** Given recorded Gemini request and stream fixtures exist, when Blood sends and consumes the fixture, then request mapping, events and usage match the golden output. `[TZ.md §3 FR-07, FR-19; §4 NFR-01, NFR-02, NFR-06]`

## Exit gate

Gate G12 opens when every scenario in `scenarios/12-providers-anthropic-gemini.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

- `rm -rf .blood build && scripts/ci.sh && rm -rf .blood build && scripts/ci.sh && python3 tests/providers/anthropic_gemini/check_provider_gate.py --check-fixtures && python3 scripts/todo.py validate` | P0 WAVE-EXIT PASS twice on clean states: 18 checks passed (build-dev, build-release, blood-check, blood-lint, blood-test, mvp0-demo, oracle-verify, oracle-selftest, corpus-verify, judge-selftest, judge-reference, bench-validate, bench-selftest, contracts-check, contracts-review, contracts-tests, parity-tests, todo-validate); blood-check ok; blood-lint 0 findings; blood-test 62/62 passed (3 Anthropic/Gemini provider tests plus existing 59 core, config, session, OpenAI provider and POC tests); deterministic report build/p0/ci-report.json sha256 37640a7d6380a38d81ae8d335455cf47701f61326238441371edbcaf7d9d0e4d identical on both clean passes; provider fixture check OK 19 scenarios matched golden wire and events: 10 Anthropic scenarios (anthropic_text_image, anthropic_thinking_tools, anthropic_redacted_thinking_max_tokens, anthropic_history_tool_result_image, anthropic_error_http_401, anthropic_error_stream_event, anthropic_truncated_stream, anthropic_missing_stop_reason, anthropic_stop_refusal, anthropic_malformed_tool_json) and 9 Gemini scenarios (gemini_text_image, gemini_thinking_tools, gemini_history_tool_result_image, gemini3_history_multimodal_tool_result, gemini_max_tokens_stop, gemini_error_http_429, gemini_prompt_blocked, gemini_missing_finish_reason, gemini_safety_finish_reason) where loopback TLS mock validates exact method/path/headers/body and replays chunked SSE while Blood emits golden-identical message/events/usage/cost/stopReason/rawStopReason/responseId/errorMessage including cacheWrite1h, redacted thinking, signatures, thoughtSignature, functionResponse images, streaming partial snapshots and toolUse/length/error stop mappings; python3 tests/providers/anthropic_gemini/check_provider_gate.py prints provider gate OK and --selftest prints provider gate selftest OK proving exit 2 forbidden shortcut for edited, extra or noncanonical goldens, fixtures, oracle provider fixture, hardcoded fixture data, replay fs access, missing protocol markers or missing module; planted mutations 37/37 caught: 25 source mutants (Anthropic HTTP 401 shape, raw SSE error, truncated message, missing stop reason, refusal mapping, redacted flag, thinking signature, cacheWrite1h, malformed tool argumentsError, eager_input_streaming wire, error tool-result image splitting; Gemini HTTP 429 body, prompt blocked format, missing finish format, safety stop error, reasoning usage, cacheRead input, thought signatures, requiresToolCallId functionCall id, multimodal functionResponse, toolConfig mode, MAX_TOKENS mapping, thought flag, functionCall delta, toolUse finish) and 8 gate tamper cases (golden edited/extra, fixture, oracle, hardcoded fixture token, fs replay, missing marker/module), baseline checks and clean gate/selftest; todo.py validate OK | Linux Nix Blood 0.0.25 offline toolchain; Anthropic Messages and Gemini modules are library-level and not yet wired into CLI/RPC (tasks 13-15); reference goldens and fixtures captured from pi-ai 1.12.0 via capture_reference.mjs, untouched and protected by tests/providers/anthropic_gemini/golden/MANIFEST.sha256 and tests/providers/anthropic_gemini/fixtures/MANIFEST.sha256 with oracle corpus provider fixture hash verified; shared OpenAI provider structs extended with optional cacheWrite1h/redacted/thoughtSignature/isError fields preserving existing OpenAI tests; no live network used, loopback TLS mock and openssl CLI transport only; tests write /tmp/bloodpi-anthgem-{actual,log}-*.json for gate --check-fixtures diff diagnostics; retries/OAuth/subscriptions/custom base URLs and streamSimple thinking-config wiring remain tasks 33-34; blood-lint 0 findings
