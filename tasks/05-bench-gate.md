---
id: "05"
title: "Implement the honest bench gate, baseline and planted-slow failure"
priority: P0
status: done
depends_on: ["G04"]
gate_out: G05
tz: ["§3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09"]
scenarios: ["scenarios/05-bench-gate.feature"]
contracts: ["docs/contracts/perf.md", "docs/contracts/oracle.md"]
files: ["scripts/bench_gate.py", "bench/", "bench/baseline.json"]
---

# 05 — Implement the honest bench gate, baseline and planted-slow failure

## Outcome

The bench gate measures reference pi and candidate on the same host, corpus and thresholds, records median-of-five metrics and exits 2 on any threshold miss or planted slowdown.

## Subtasks

### 05.1 Implement bench runner and same-host baseline

- **Bad path -- Reference and candidate run different workloads.** Given bench runner feeds different fixture inputs or host settings to reference and candidate, when baseline validation runs, then the gate exits 2 and reports the workload mismatch; invariant: both sides always execute the identical corpus and measurement procedure. `[TZ.md §3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the bench gate compares cached outputs or changes thresholds to pass, when the implement bench runner and same-host baseline check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09]`
- **Happy path -- Bench runner records same-host baseline.** Given reference and candidate commands and corpus are configured, when the runner measures cold start, RSS, session load, loop overhead and shutdown, then the baseline JSON contains median-of-five values, commands and limits. `[TZ.md §3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09]`

### 05.2 Enforce thresholds and planted-slow self-test

- **Bad path -- Planted slow candidate exits 0.** Given a candidate is forced slower than the threshold or emits mismatched checksums, when the bench gate runs, then the gate exits 2 with the failing metric and threshold; invariant: a slow or broken candidate can never pass the gate. `[TZ.md §3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09]`
- **Bad path -- Shortcut rejected.** Given the bench gate compares cached outputs or changes thresholds to pass, when the enforce thresholds and planted-slow self-test check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09]`
- **Happy path -- Normal candidate passes and planted slow candidate fails.** Given a passing candidate and a planted-slow candidate are available, when the gate runs both modes, then normal mode exits 0 with recorded metrics and planted mode exits 2. `[TZ.md §3 FR-17, FR-20; §4 NFR-03, NFR-04, NFR-08, NFR-09]`

## Exit gate

Gate G05 opens when every scenario in `scenarios/05-bench-gate.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

- `python3 scripts/bench_gate.py record --baseline bench/baseline.json && python3 scripts/bench_gate.py selftest && python3 scripts/bench_gate.py validate && python3 scripts/todo.py validate` | bench baseline recorded: 7 metrics, runs=5, warmup=1, reference=/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/bin/pi -> /home/anonymous/Projects/bloodpi/bench/baseline.json; bench gate selftest OK: 88 checks (runs=5 median baseline, workload mismatch, threshold shortcut, planted slow, checksum mismatch, live probe calls); bench baseline OK: 7 metrics, runs=5, warmup=1, corpus bloodpi-bench-v1 rev bloodpi-bench-corpus-1; Valid TZ, TODO, task files, scenarios, contracts, card and ledger. | wall-clock medians measured on this host with loopback mock providers and isolated workdirs; baseline recorded from frozen reference pi; synthetic selftest uses local fake binaries and a 120ms planted delay; the real reference as candidate fails threshold as expected; future Blood candidate is checked with --candidate
