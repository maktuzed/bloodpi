---
id: "01"
title: "Freeze reference oracle pi 1.12.0 and testbed"
priority: P0
status: done
depends_on: []
gate_out: G01
tz: ["§3 FR-01, FR-20; §4 NFR-10, NFR-12"]
scenarios: ["scenarios/01-freeze-oracle-testbed.feature"]
contracts: ["docs/contracts/oracle.md", "docs/contracts/rdd-artifacts.md"]
files: ["oracle/", "scripts/record_oracle.sh", "docs/contracts/oracle.md"]
---

# 01 — Freeze reference oracle pi 1.12.0 and testbed

## Outcome

Reference pi 1.12.0, its Node runtime, version metadata and a repeatable testbed invocation are frozen read-only so every later gate measures compatibility against one immutable oracle.

## Subtasks

### 01.1 Pin reference binary and runtime

- **Bad path -- Missing reference binary.** Given the installed pi 1.12.0 path is absent or changed, when oracle bootstrap runs, then bootstrap exits 2 and names the missing or mismatched oracle path; invariant: oracle bootstrap never falls back to another pi version. `[TZ.md §3 FR-01, FR-20; §4 NFR-10, NFR-12]`
- **Bad path -- Shortcut rejected.** Given a hardcoded version string is substituted for reading the frozen oracle, when the pin reference binary and runtime check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01, FR-20; §4 NFR-10, NFR-12]`
- **Happy path -- Reference pinned from the real install.** Given installed pi 1.12.0 and its Node runtime are available, when oracle bootstrap records path, version and package hashes, then the oracle manifest contains verified immutable metadata and the probe exits 0. `[TZ.md §3 FR-01, FR-20; §4 NFR-10, NFR-12]`

### 01.2 Record deterministic oracle invocation

- **Bad path -- Oracle invocation leaks environment.** Given the oracle is invoked with ambient API keys or changing cwd, when the testbed runs a fixture twice, then the testbed exits 2 on non-identical normalized output; invariant: oracle invocations isolate environment and cwd and stay reproducible. `[TZ.md §3 FR-01, FR-20; §4 NFR-10, NFR-12]`
- **Bad path -- Shortcut rejected.** Given a hardcoded version string is substituted for reading the frozen oracle, when the record deterministic oracle invocation check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01, FR-20; §4 NFR-10, NFR-12]`
- **Happy path -- Oracle runs a fixture twice identically.** Given clean environment and fixed working directory are set, when the testbed runs one probe fixture twice, then both runs produce identical normalized output and exit 0. `[TZ.md §3 FR-01, FR-20; §4 NFR-10, NFR-12]`

## Exit gate

Gate G01 opens when every scenario in `scenarios/01-freeze-oracle-testbed.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence



- `scripts/record_oracle.sh verify && scripts/record_oracle.sh probe && scripts/record_oracle.sh selftest` | pi 1.12.0 node v22.23.2 Linux/x86_64 verified with 6 SHA-256 hashes; probe pi-cli-basic-v1 11280 bytes 2 identical isolated runs; 9/9 self-tests OK (missing path, wrong version, hash shortcut, manifest version lie, non-identical runs, golden mismatch, env/cwd isolation, deterministic freeze, real probe); mutant PATH fallback test failed before fix | local Nix store oracle on Linux/x86_64; probe is bootstrap CLI fixture, full corpus in task 03
- `scripts/record_oracle.sh verify && scripts/record_oracle.sh probe && scripts/record_oracle.sh selftest` | pi 1.12.0 node v22.23.2 Linux/x86_64 verified with 6 SHA-256 hashes; probe pi-cli-basic-v1 11280 bytes 2 identical isolated runs; 9/9 self-tests OK (missing path, wrong version, hash shortcut, manifest version lie, non-identical runs, golden mismatch, env/cwd isolation, deterministic freeze, real probe); mutant PATH fallback test failed before fix | local Nix store oracle on Linux/x86_64; probe is bootstrap CLI fixture, full corpus in task 03

