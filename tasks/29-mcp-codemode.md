---
id: "29"
title: "Implement MCP and codemode compatibility through unmodified upstream packages"
priority: P0
status: pending
depends_on: ["G28"]
gate_out: G29
tz: ["§3 FR-13, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11"]
scenarios: ["scenarios/29-mcp-codemode.feature"]
contracts: ["docs/contracts/extensions-bridge.md", "docs/contracts/security.md"]
files: ["host/mcp_bridge.blood", "host/codemode_bridge.blood", "tests/extensions/mcp_codemode/"]
---

# 29 — Implement MCP and codemode compatibility through unmodified upstream packages

## Outcome

Unmodified upstream MCP clients and codemode QuickJS-WASI run through the compatibility host with reference-identical tool exposure, execution results, lifecycle and errors.

## Subtasks

### 29.1 MCP stdio/HTTP client, tool exposure and lifecycle

- **Bad path -- MCP server failure or hang leaks child or hangs core.** Given an MCP fixture server returns an error, hangs or closes unexpectedly, when the MCP lifecycle check runs, then it exits 2 on hung core, leaked child/fd or wrong diagnostic; invariant: MCP failures are bounded and cleanly terminate the server process. `[TZ.md §3 FR-13, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11]`
- **Bad path -- Shortcut rejected.** Given MCP or codemode is replaced by native stubs that skip the upstream packages, when the mcp stdio/http client, tool exposure and lifecycle check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-13, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11]`
- **Happy path -- MCP tools and lifecycle match reference.** Given local stdio and HTTP MCP fixture servers exist, when reference and bloodpi connect, list/call tools and stop servers, then tool lists, results, errors and process cleanup match the oracle. `[TZ.md §3 FR-13, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11]`

### 29.2 Codemode QuickJS-WASI execution and errors

- **Bad path -- Codemode timeout or syntax error mishandled.** Given a codemode fixture runs valid code, throws, times out or returns non-JSON output, when the codemode check runs, then it exits 2 on wrong result/error, host leak or timeout not enforced; invariant: codemode execution is bounded and errors match reference. `[TZ.md §3 FR-13, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11]`
- **Bad path -- Shortcut rejected.** Given MCP or codemode is replaced by native stubs that skip the upstream packages, when the codemode quickjs-wasi execution and errors check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-13, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11]`
- **Happy path -- Codemode results and errors match.** Given codemode fixture tasks covering success and failure exist, when Blood runs them through the unmodified upstream package in the host, then outputs, errors, timeout behavior and resource cleanup match the oracle. `[TZ.md §3 FR-13, FR-14; §4 NFR-01, NFR-02, NFR-07, NFR-11]`

## Exit gate

Gate G29 opens when every scenario in `scenarios/29-mcp-codemode.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
