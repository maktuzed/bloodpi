---
id: "04"
title: "Implement the deterministic parity judge and planted-failure self-tests"
priority: P0
status: done
depends_on: ["G03"]
gate_out: G04
tz: ["§3 FR-01, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09, NFR-10"]
scenarios: ["scenarios/04-parity-judge.feature"]
contracts: ["docs/contracts/oracle.md", "docs/contracts/perf.md", "docs/contracts/rdd-artifacts.md"]
files: ["scripts/parity_judge.py", "tests/parity/"]
---

# 04 — Implement the deterministic parity judge and planted-failure self-tests

## Outcome

A standalone parity judge runs any fixture category against a candidate, applies only documented normalization and exits 0 on full match or 2 on the first semantic diff with a clear report.

## Subtasks

### 04.1 Implement comparator and diff report

- **Bad path -- Semantic mismatch hidden by over-normalization.** Given candidate output differs in event order, exit code or session bytes but a normalization rule hides it, when the judge compares the fixture, then the judge exits 2 and prints the mismatch category and invariant; invariant: normalization removes only documented non-deterministic fields. `[TZ.md §3 FR-01, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09, NFR-10]`
- **Bad path -- Shortcut rejected.** Given the judge always exits 0 or special-cases fixture names, when the implement comparator and diff report check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09, NFR-10]`
- **Happy path -- Comparator matches identical fixture output.** Given candidate output equals normalized golden bytes and events, when the judge runs one fixture, then it exits 0 and prints a concise pass report. `[TZ.md §3 FR-01, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09, NFR-10]`

### 04.2 Wire judge into tracker and negative self-tests

- **Bad path -- Planted corrupted fixture passes.** Given a planted bad fixture with a wrong exit code or truncated frame is evaluated, when the judge self-test runs, then the self-test exits 2 because the planted corruption was not caught; invariant: every planted corruption must make the judge fail. `[TZ.md §3 FR-01, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09, NFR-10]`
- **Bad path -- Shortcut rejected.** Given the judge always exits 0 or special-cases fixture names, when the wire judge into tracker and negative self-tests check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09, NFR-10]`
- **Happy path -- Judge catches planted bad fixtures and accepts good ones.** Given a set of planted bad fixtures and matching valid fixtures exists, when the self-test runs the judge over both sets, then every bad fixture exits 2 and every valid fixture exits 0. `[TZ.md §3 FR-01, FR-20; §4 NFR-01, NFR-03, NFR-04, NFR-09, NFR-10]`

## Exit gate

Gate G04 opens when every scenario in `scenarios/04-parity-judge.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

- `python3 scripts/parity_judge.py selftest && python3 -m unittest discover -s tests/parity && python3 scripts/parity_judge.py --candidate /nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/bin/pi && python3 scripts/todo.py validate` | parity judge selftest OK: 37 checks (valid fixtures accepted via candidate-output and live fake candidate; planted wrong exit code, truncated TUI frame, reordered events, changed session bytes, changed wire path and undocumented normalization rule exit 2 with mismatch category and invariant; tracker report schema verified; missing candidate/output and unknown fixture exit 2); unittest 1/1 OK; live reference candidate parity judge PASS 16/16 fixtures across 12 categories; validate OK | Linux Nix store pi 1.12.0 oracle; candidate-output is an offline normalized output map; live runner uses loopback mock servers and isolated sandboxes; future Blood candidate uses --candidate; tracker handoff via --report JSON
