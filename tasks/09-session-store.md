---
id: "09"
title: "Implement the session model, JSONL parser/writer, migrations and branch tree"
priority: P0
status: done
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

- `rm -rf .blood build && scripts/ci.sh && rm -rf .blood build && scripts/ci.sh && python3 scripts/todo.py validate` | P0 WAVE-EXIT PASS twice on clean states: 18 checks passed (build-dev, build-release, blood-check, blood-lint, blood-test, mvp0-demo, oracle-verify, oracle-selftest, corpus-verify, judge-selftest, judge-reference, bench-validate, bench-selftest, contracts-check, contracts-review, contracts-tests, parity-tests, todo-validate); blood-check ok; blood-lint 0 findings; blood-test 48/48 passed (core jsonl 1, session 10, http 3, sse 3, tls 1, json/fs/process/log/util 23, provider-stream POC 7); deterministic report build/p0/ci-report.json sha256 37640a7d6380a38d81ae8d335455cf47701f61326238441371edbcaf7d9d0e4d identical on both clean passes; session golden round-trip matches full_session.jsonl, deterministic append sequence matches append_expected.jsonl, legacy v1/v2 migrations match migrated goldens, malformed fixtures report structured errors without rewriting, tree/labels and context/projection match reference-captured tree_expected.json, context_expected.json and context_projection_expected.json, fork and branched session preserve/rechain entries and replay labels, read-only durability failure preserves old file and rolls back memory; python3 tests/session/check_session_gate.py prints session gate OK and --selftest proves exit 2 forbidden shortcut for normalized golden and edited golden/oracle fixtures; python3 tests/session/check_session_durability.py prints session durability check OK; planted mutations normalize serialization, accept malformed JSONL, skip v1 migration, drop rollback and drop branched labels produced failing targeted tests or gate exit 2; validate OK | Linux Nix Blood 0.0.25 offline toolchain; deterministic 8-hex FNV-1a ids for self-authored append/migration/branch fixtures are test hooks with UUID fallback in production; reference-derived tree/context goldens untouched and oracle session/basic.json hash verified; golden fixtures protected by tests/session/golden/MANIFEST.sha256; session store library not yet wired into CLI/RPC (tasks 10-15); no live network used
