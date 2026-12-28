---
id: "08"
title: "PoC: Blood HTTP/TLS/SSE streaming to a mock OpenAI-compatible provider"
priority: P0
status: pending
depends_on: ["G07"]
gate_out: G08
tz: ["§3 FR-07, FR-17; §4 NFR-02, NFR-03, NFR-04, NFR-08"]
scenarios: ["scenarios/08-poc-http-tls-sse.feature"]
contracts: ["docs/contracts/providers.md", "docs/contracts/perf.md", "docs/contracts/security.md"]
files: ["src/core/http.blood", "src/core/tls.blood", "src/core/sse.blood", "tests/poc/provider_stream/"]
---

# 08 — PoC: Blood HTTP/TLS/SSE streaming to a mock OpenAI-compatible provider

## Outcome

A runnable PoC proves Blood can open TLS, send an HTTP request and parse streaming SSE chunks including tool-call deltas, usage, abort and disconnect cleanup against a local mock provider.

## Subtasks

### 08.1 HTTP/TLS client with incremental SSE parser

- **Bad path -- Truncated TLS or SSE frame accepted.** Given the mock server sends a truncated TLS record or incomplete SSE event and closes, when the PoC stream check runs, then the PoC exits 2 with an incomplete-stream error and closes resources; invariant: incomplete stream data is never reported as a complete response. `[TZ.md §3 FR-07, FR-17; §4 NFR-02, NFR-03, NFR-04, NFR-08]`
- **Bad path -- Shortcut rejected.** Given the PoC reads a canned response from disk instead of reading the HTTP socket, when the http/tls client with incremental sse parser check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-07, FR-17; §4 NFR-02, NFR-03, NFR-04, NFR-08]`
- **Happy path -- Mock provider streams a complete SSE response.** Given a local mock OpenAI-compatible TLS server is configured, when the PoC sends one request and parses the streamed chunks, then the parsed event list and usage match the fixture and the PoC exits 0. `[TZ.md §3 FR-07, FR-17; §4 NFR-02, NFR-03, NFR-04, NFR-08]`

### 08.2 Streaming tool-call deltas, abort and disconnect cleanup

- **Bad path -- Abort or disconnect leaks a process or hangs.** Given the stream is aborted mid-response or the mock server drops the connection, when the PoC abort check runs with a timeout, then the PoC emits a terminal abort/disconnect error and exits 2 or 0 per fixture without leaking a child or fd; invariant: abort and disconnect always terminate the stream and free resources. `[TZ.md §3 FR-07, FR-17; §4 NFR-02, NFR-03, NFR-04, NFR-08]`
- **Bad path -- Shortcut rejected.** Given the PoC reads a canned response from disk instead of reading the HTTP socket, when the streaming tool-call deltas, abort and disconnect cleanup check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-07, FR-17; §4 NFR-02, NFR-03, NFR-04, NFR-08]`
- **Happy path -- Abort emits terminal error and closes transport.** Given an in-flight mock stream is available, when the test aborts it and inspects the event stream and process state, then the terminal error matches the contract, the socket closes and no orphan remains. `[TZ.md §3 FR-07, FR-17; §4 NFR-02, NFR-03, NFR-04, NFR-08]`

## Exit gate

Gate G08 opens when every scenario in `scenarios/08-poc-http-tls-sse.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
