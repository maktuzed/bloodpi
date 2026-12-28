---
id: "09"
title: "Implement the session model, JSONL parser/writer, migrations and branch tree"
priority: P0
status: pending
depends_on: ["G08"]
gate_out: G09
tz: ["§3 FR-04, FR-18; §4 NFR-05, NFR-01, NFR-10"]
scenarios: ["scenarios/09-session-store.feature"]
contracts: ["docs/contracts/session-format.md", "docs/contracts/oracle.md"]
files: ["src/core/session.blood", "src/core/jsonl.blood", "tests/session/"]
---

# 09 — Implement the session model, JSONL parser/writer, migrations and branch tree

## Outcome

Blood reads and writes all reference session JSONL entry types, performs legacy migrations, supports resume/fork/tree/labels, and uses atomic writes that survive crashes.

## Subtasks

### 09.1 Read/write all entry types with atomic writes

- **Bad path -- Partial write on crash or ENOSPC.** Given a session write is interrupted by kill -9 or runs on a full/read-only filesystem, when the session durability check runs, then the check exits 2 unless the old file remains valid or the new file is complete and valid; invariant: session writes never leave a truncated or corrupt file. `[TZ.md §3 FR-04, FR-18; §4 NFR-05, NFR-01, NFR-10]`
- **Bad path -- Shortcut rejected.** Given session files are normalized into a new format or oracle fixtures are edited, when the read/write all entry types with atomic writes check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-04, FR-18; §4 NFR-05, NFR-01, NFR-10]`
- **Happy path -- All session entry types round-trip atomically.** Given golden sessions with messages, tools, thinking, compaction, labels and custom entries exist, when Blood reads and rewrites them through the session store, then normalized output matches the golden files and the durability check passes. `[TZ.md §3 FR-04, FR-18; §4 NFR-05, NFR-01, NFR-10]`

### 09.2 Resume, fork, tree, labels and legacy migration

- **Bad path -- Malformed or legacy session is dropped silently.** Given a truncated, malformed or older-version session fixture is loaded, when the session oracle test runs, then it exits 2 and emits the reference diagnostic without rewriting the file; invariant: invalid input never corrupts state or silently drops entries. `[TZ.md §3 FR-04, FR-18; §4 NFR-05, NFR-01, NFR-10]`
- **Bad path -- Shortcut rejected.** Given session files are normalized into a new format or oracle fixtures are edited, when the resume, fork, tree, labels and legacy migration check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-04, FR-18; §4 NFR-05, NFR-01, NFR-10]`
- **Happy path -- Resume, fork, tree and migration match oracle.** Given valid legacy sessions and golden resume/fork histories are available, when Blood migrates or traverses them and writes derived sessions, then session bytes, tree nodes, labels and diagnostics match the oracle. `[TZ.md §3 FR-04, FR-18; §4 NFR-05, NFR-01, NFR-10]`

## Exit gate

Gate G09 opens when every scenario in `scenarios/09-session-store.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
