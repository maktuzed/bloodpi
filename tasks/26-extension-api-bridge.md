---
id: "26"
title: "Implement the full extension API bridge: events, hooks, tools, commands, providers and ctx"
priority: P0
status: pending
depends_on: ["G25"]
gate_out: G26
tz: ["§3 FR-11, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11"]
scenarios: ["scenarios/26-extension-api-bridge.feature"]
contracts: ["docs/contracts/extensions-bridge.md", "docs/contracts/security.md"]
files: ["host/api_bridge.blood", "host/upstream-shim/", "tests/extensions/api/"]
---

# 26 — Implement the full extension API bridge: events, hooks, tools, commands, providers and ctx

## Outcome

The bridge exposes the complete reference extension API surface: all hook/event names and ordering, registerTool/Command/Provider, ctx session/model/ui/status calls, waitForIdle, sendUserMessage and error propagation.

## Subtasks

### 26.1 Hooks, events, tools, commands and providers registration

- **Bad path -- Hook ordering or registration mismatch.** Given a synthetic extension registers hooks, a tool, a command and a provider and the event sequence is exercised, when the API matrix check runs, then it exits 2 on missing hook, wrong order, schema mismatch or wrong provider dispatch; invariant: all documented extension registration and hook semantics match reference. `[TZ.md §3 FR-11, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11]`
- **Bad path -- Shortcut rejected.** Given the bridge exposes only a hardcoded API subset or forks extension semantics, when the hooks, events, tools, commands and providers registration check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-11, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11]`
- **Happy path -- Hooks, events, registrations and providers match.** Given the synthetic API matrix extension and reference transcripts exist, when both reference and bloodpi run it through the compatibility host, then event ordering, tool schemas, command and provider behavior match the oracle. `[TZ.md §3 FR-11, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11]`

### 26.2 Context/session/model/ui/status calls and error propagation

- **Bad path -- Context call mutates wrong session or hangs.** Given an extension invokes ctx session/model/ui/status/waitForIdle/sendUserMessage and throws in a hook, when the ctx API check runs, then it exits 2 on wrong session state, hang, lost error or leaked state; invariant: ctx calls affect only the active session and errors propagate like reference. `[TZ.md §3 FR-11, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11]`
- **Bad path -- Shortcut rejected.** Given the bridge exposes only a hardcoded API subset or forks extension semantics, when the context/session/model/ui/status calls and error propagation check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-11, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11]`
- **Happy path -- Context API and error propagation match.** Given synthetic extensions exercising ctx calls and thrown errors exist, when Blood and reference run the extensions with scripted inputs, then state changes, events, returned values and error surfaces match the oracle. `[TZ.md §3 FR-11, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11]`

## Exit gate

Gate G26 opens when every scenario in `scenarios/26-extension-api-bridge.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
