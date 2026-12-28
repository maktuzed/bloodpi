---
id: "35"
title: "Harden compaction and long-session edge cases"
priority: P0
status: pending
depends_on: ["G34"]
gate_out: G35
tz: ["§3 FR-18, FR-04, FR-05; §4 NFR-05, NFR-01, NFR-04"]
scenarios: ["scenarios/35-session-edges.feature"]
contracts: ["docs/contracts/session-format.md", "docs/contracts/oracle.md"]
files: ["src/core/session_recovery.blood", "tests/session/edges/"]
---

# 35 — Harden compaction and long-session edge cases

## Outcome

Compaction overflow, fork/replay, concurrent sessions, crash recovery, malformed/legacy files, large outputs/images and soak scenarios preserve reference behavior and data integrity.

## Subtasks

### 35.1 Overflow, forced compaction, fork/replay and large payloads

- **Bad path -- Compaction loses tool result or duplicates messages.** Given a long fixture triggers overflow/forced compaction and fork/replay with large outputs/images, when the compaction parity check runs, then it exits 2 on missing tool result, duplicate message, wrong summary or session diff; invariant: compaction preserves every message invariant and matches reference session output. `[TZ.md §3 FR-18, FR-04, FR-05; §4 NFR-05, NFR-01, NFR-04]`
- **Bad path -- Shortcut rejected.** Given session edge tests use tiny happy-only fixtures, when the overflow, forced compaction, fork/replay and large payloads check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-18, FR-04, FR-05; §4 NFR-05, NFR-01, NFR-04]`
- **Happy path -- Compaction and large-payload edge fixtures pass.** Given long transcript fixtures and golden compacted sessions exist, when Blood replays and compacts them, then normalized session bytes, events and invariants match the oracle. `[TZ.md §3 FR-18, FR-04, FR-05; §4 NFR-05, NFR-01, NFR-04]`

### 35.2 Concurrency, crash recovery, malformed legacy files and soak

- **Bad path -- Concurrent/crash/ENOSPC corrupts or loses session.** Given two sessions run concurrently, the process is killed mid-write or the disk is full, when the recovery/soak check runs, then it exits 2 on corrupt/truncated session, lost acknowledged event or resource leak, leaving only valid files; invariant: recovery never loses acknowledged data and leaves old or new valid files. `[TZ.md §3 FR-18, FR-04, FR-05; §4 NFR-05, NFR-01, NFR-04]`
- **Bad path -- Shortcut rejected.** Given session edge tests use tiny happy-only fixtures, when the concurrency, crash recovery, malformed legacy files and soak check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-18, FR-04, FR-05; §4 NFR-05, NFR-01, NFR-04]`
- **Happy path -- Concurrency, crash recovery and soak pass.** Given concurrent/crash/ENOSPC fixtures and soak workload exist, when Blood runs them and inspects files/fds/processes, then all sessions remain valid, acknowledged data is present and soak metrics stay bounded. `[TZ.md §3 FR-18, FR-04, FR-05; §4 NFR-05, NFR-01, NFR-04]`

## Exit gate

Gate G35 opens when every scenario in `scenarios/35-session-edges.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
