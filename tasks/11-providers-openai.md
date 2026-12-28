---
id: "11"
title: "Implement OpenAI Chat Completions and Responses provider transports"
priority: P0
status: pending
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

Pending (task not started).
