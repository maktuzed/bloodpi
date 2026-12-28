---
id: "39"
title: "Implement migration, rollback, launcher, documentation sync and real pi-kit session check"
priority: P0
status: pending
depends_on: ["G38"]
gate_out: G39
tz: ["§3 FR-16, FR-04, FR-09; §4 NFR-05, NFR-06, NFR-10, NFR-12"]
scenarios: ["scenarios/39-migration-rollback.feature"]
contracts: ["docs/contracts/cli.md", "docs/contracts/session-format.md", "docs/contracts/security.md"]
files: ["scripts/install_launcher.sh", "docs/migration.md", "tests/rollback/"]
---

# 39 — Implement migration, rollback, launcher, documentation sync and real pi-kit session check

## Outcome

The launcher switches cleanly between bloodpi and reference pi on shared ~/.pi data, rollback works with zero conversion or data loss, real pi-kit sessions run, and docs/contracts are synchronized.

## Subtasks

### 39.1 Launcher switch and in-place rollback on shared data

- **Bad path -- Rollback requires migration or loses data.** Given bloodpi writes settings and sessions, then the launcher switches back to reference pi, when the rollback check runs, then it exits 2 if reference pi cannot open them, conversion is required or any file is lost/changed unexpectedly; invariant: rollback is in-place, lossless and needs no format migration. `[TZ.md §3 FR-16, FR-04, FR-09; §4 NFR-05, NFR-06, NFR-10, NFR-12]`
- **Bad path -- Shortcut rejected.** Given rollback deletes or rewrites files or tests run only on a fresh copy, when the launcher switch and in-place rollback on shared data check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-16, FR-04, FR-09; §4 NFR-05, NFR-06, NFR-10, NFR-12]`
- **Happy path -- In-place rollback on shared ~/.pi data passes.** Given a populated temp HOME with reference sessions/settings exists, when bloodpi and reference pi run against it through the launcher, then both open/write sessions and reference pi reads bloodpi output without conversion. `[TZ.md §3 FR-16, FR-04, FR-09; §4 NFR-05, NFR-06, NFR-10, NFR-12]`

### 39.2 Real pi-kit session, docs/contracts sync and secret scan

- **Bad path -- Docs/contracts stale or secret leak in artifacts.** Given a real pi-kit session runs, docs/contracts are compared with oracle behavior and a secret canary scan runs, when the docs/security check runs, then it exits 2 on stale contract/doc, failed pi-kit flow or leaked canary; invariant: documentation matches implemented behavior and no secret appears in artifacts. `[TZ.md §3 FR-16, FR-04, FR-09; §4 NFR-05, NFR-06, NFR-10, NFR-12]`
- **Bad path -- Shortcut rejected.** Given rollback deletes or rewrites files or tests run only on a fresh copy, when the real pi-kit session, docs/contracts sync and secret scan check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-16, FR-04, FR-09; §4 NFR-05, NFR-06, NFR-10, NFR-12]`
- **Happy path -- Real pi-kit session and docs/security checks pass.** Given pi-kit, docs and canary fixtures exist, when Blood runs the real pi-kit session and scans outputs/docs, then flow matches reference, docs/contracts are in sync and canary scan is clean. `[TZ.md §3 FR-16, FR-04, FR-09; §4 NFR-05, NFR-06, NFR-10, NFR-12]`

## Exit gate

Gate G39 opens when every scenario in `scenarios/39-migration-rollback.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
