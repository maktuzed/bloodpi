---
id: "25"
title: "PoC: load an unmodified TypeScript extension via the Node compatibility host over authenticated Blood RPC"
priority: P0
status: pending
depends_on: ["G24"]
gate_out: G25
tz: ["§3 FR-11, FR-14; §4 NFR-02, NFR-06, NFR-07, NFR-11"]
scenarios: ["scenarios/25-poc-extension-host.feature"]
contracts: ["docs/contracts/extensions-bridge.md", "docs/contracts/security.md"]
files: ["host/bridge.blood", "host/shim/", "tests/extensions/poc/"]
---

# 25 — PoC: load an unmodified TypeScript extension via the Node compatibility host over authenticated Blood RPC

## Outcome

A runnable PoC starts a lazy authenticated Node compatibility host from Blood, loads one unmodified upstream TypeScript extension, and observes its hook/tool/command effect through RPC without editing the extension.

## Subtasks

### 25.1 Authenticated local bridge and host lifecycle

- **Bad path -- Unauthenticated connection accepted or orphan host remains.** Given a rogue local process connects without the token or the host is killed mid-session, when the bridge security/lifecycle test runs, then it exits 2 on accepted unauthenticated input, orphan process or leaked token; invariant: bridge is local authenticated only and shutdown leaves no orphan host. `[TZ.md §3 FR-11, FR-14; §4 NFR-02, NFR-06, NFR-07, NFR-11]`
- **Bad path -- Shortcut rejected.** Given the host fakes the extension result or writes session files directly, when the authenticated local bridge and host lifecycle check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-11, FR-14; §4 NFR-02, NFR-06, NFR-07, NFR-11]`
- **Happy path -- Bridge handshake and lifecycle pass.** Given a local test harness offers valid and invalid bridge clients, when Blood spawns the host and the test performs/handshakes/closes it, then valid client works, invalid is rejected, shutdown closes host and fds cleanly. `[TZ.md §3 FR-11, FR-14; §4 NFR-02, NFR-06, NFR-07, NFR-11]`

### 25.2 Unmodified upstream extension hook, tool and command

- **Bad path -- Extension needs edits or hook effect missing.** Given an unmodified upstream example extension registers a hook/tool/command and loads via the host, when the PoC extension check runs, then it exits 2 if the extension source was modified or the observable effect differs from reference; invariant: extension code runs unmodified and its observable effect matches reference. `[TZ.md §3 FR-11, FR-14; §4 NFR-02, NFR-06, NFR-07, NFR-11]`
- **Bad path -- Shortcut rejected.** Given the host fakes the extension result or writes session files directly, when the unmodified upstream extension hook, tool and command check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-11, FR-14; §4 NFR-02, NFR-06, NFR-07, NFR-11]`
- **Happy path -- Unmodified extension effect matches reference.** Given reference pi and host load the same extension with recorded inputs, when Blood runs the extension through the bridge and compares events, then hook invocation, tool result and command output match the reference transcript. `[TZ.md §3 FR-11, FR-14; §4 NFR-02, NFR-06, NFR-07, NFR-11]`

## Exit gate

Gate G25 opens when every scenario in `scenarios/25-poc-extension-host.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
