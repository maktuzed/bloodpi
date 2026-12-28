---
id: "12"
title: "Implement Anthropic Messages and Gemini provider transports"
priority: P0
status: pending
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

Pending (task not started).
