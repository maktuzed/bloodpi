---
id: "34"
title: "Implement OAuth, subscriptions and provider failure/retry/idle edge parity"
priority: P0
status: pending
depends_on: ["G33"]
gate_out: G34
tz: ["§3 FR-08, FR-19; §4 NFR-01, NFR-06, NFR-09"]
scenarios: ["scenarios/34-auth-retry-edges.feature"]
contracts: ["docs/contracts/providers.md", "docs/contracts/security.md"]
files: ["src/core/auth.blood", "src/core/oauth.blood", "src/core/retry.blood", "tests/providers/auth/"]
---

# 34 — Implement OAuth, subscriptions and provider failure/retry/idle edge parity

## Outcome

OAuth login/refresh/logout, subscriptions/service tiers, retry/backoff, 401/429/5xx, malformed SSE, disconnect, abort and idle timeouts match reference behavior without leaking secrets.

## Subtasks

### 34.1 OAuth login/refresh/logout and credential store parity

- **Bad path -- Token leak or wrong refresh corrupts state.** Given OAuth fixtures cover login, refresh, logout, expired tokens and a canary secret in errors, when the auth fixture check runs, then it exits 2 on leaked canary, wrong token state or corrupt credential store; invariant: credentials stay secret and auth state transitions match reference. `[TZ.md §3 FR-08, FR-19; §4 NFR-01, NFR-06, NFR-09]`
- **Bad path -- Shortcut rejected.** Given retry logic sleeps or loops differently from reference or hardcodes success, when the oauth login/refresh/logout and credential store parity check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-08, FR-19; §4 NFR-01, NFR-06, NFR-09]`
- **Happy path -- OAuth flows and credential store match.** Given local OAuth stub server and credential fixtures exist, when Blood performs login/refresh/logout against the stub, then state, requests, errors and redacted logs match the oracle with no canary leak. `[TZ.md §3 FR-08, FR-19; §4 NFR-01, NFR-06, NFR-09]`

### 34.2 Provider error, retry, idle and abort edge parity

- **Bad path -- Wrong retry or duplicate request leaves half session.** Given fixtures return 401/429/5xx, malformed SSE, disconnect, idle timeout and abort at different phases, when the provider edge check runs, then it exits 2 on wrong retry count/delay, duplicate request, missing terminal error or half-recorded turn; invariant: retries and failures match reference and preserve session integrity. `[TZ.md §3 FR-08, FR-19; §4 NFR-01, NFR-06, NFR-09]`
- **Bad path -- Shortcut rejected.** Given retry logic sleeps or loops differently from reference or hardcodes success, when the provider error, retry, idle and abort edge parity check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-08, FR-19; §4 NFR-01, NFR-06, NFR-09]`
- **Happy path -- Provider failure/retry/idle edge fixtures pass.** Given recorded mock server sequences and golden transcripts exist, when Blood runs each error/retry sequence, then request counts, retry timing normalization, events and session state match the oracle. `[TZ.md §3 FR-08, FR-19; §4 NFR-01, NFR-06, NFR-09]`

## Exit gate

Gate G34 opens when every scenario in `scenarios/34-auth-retry-edges.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
