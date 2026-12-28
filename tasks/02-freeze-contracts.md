---
id: "02"
title: "Freeze CLI, RPC, session, tools, provider, extension, TUI and performance contracts"
priority: P0
status: done
depends_on: ["G01"]
gate_out: G02
tz: ["§3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20; §4 NFR-12, NFR-06, NFR-10"]
scenarios: ["scenarios/02-freeze-contracts.feature"]
contracts: ["docs/contracts/cli.md", "docs/contracts/rpc.md", "docs/contracts/session-format.md", "docs/contracts/tools.md", "docs/contracts/providers.md", "docs/contracts/extensions-bridge.md", "docs/contracts/tui.md", "docs/contracts/perf.md", "docs/contracts/security.md", "docs/contracts/oracle.md"]
files: ["docs/contracts/"]
---

# 02 — Freeze CLI, RPC, session, tools, provider, extension, TUI and performance contracts

## Outcome

All compatibility surfaces have a written contract derived from reference pi 1.12.0 observations and docs, frozen before implementation with explicit normalization and failure semantics.

## Subtasks

### 02.1 Capture CLI, RPC, session and tool contracts

- **Bad path -- Missing reference command in contract.** Given a reference flag, RPC command, session entry or tool behavior is omitted from the contract, when contract completeness check compares contracts with recorded reference help/transcripts, then the contract check exits 2 and names the missing surface; invariant: every observed reference surface is documented before implementation. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20; §4 NFR-12, NFR-06, NFR-10]`
- **Bad path -- Shortcut rejected.** Given a contract field is edited to match candidate behavior instead of the oracle, when the capture cli, rpc, session and tool contracts check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20; §4 NFR-12, NFR-06, NFR-10]`
- **Happy path -- CLI, RPC, session and tools contracts captured.** Given reference help, transcripts and session fixtures are available, when contract files are generated and reviewed against oracle observations, then all required sections exist with documented error and invariant rules. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20; §4 NFR-12, NFR-06, NFR-10]`

### 02.2 Capture provider, extension bridge, TUI, perf and security contracts

- **Bad path -- Unobserved behavior invented in contract.** Given a contract asserts behavior not observed in the reference or oracle fixtures, when contract review runs, then review exits 2 and flags the unsupported claim; invariant: contracts contain only reference-backed behavior or marked assumptions. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20; §4 NFR-12, NFR-06, NFR-10]`
- **Bad path -- Shortcut rejected.** Given a contract field is edited to match candidate behavior instead of the oracle, when the capture provider, extension bridge, tui, perf and security contracts check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20; §4 NFR-12, NFR-06, NFR-10]`
- **Happy path -- Provider, extension, TUI, perf and security contracts captured.** Given provider wire fixtures, TUI docs, extension examples and measured baseline exist, when contract files are written and validated, then every contract names its source evidence and failure rules. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20; §4 NFR-12, NFR-06, NFR-10]`

## Exit gate

Gate G02 opens when every scenario in `scenarios/02-freeze-contracts.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence



- `python3 docs/contracts/check_contracts.py && python3 docs/contracts/review_contracts.py && python3 docs/contracts/tests/test_contracts.py` | 11 contracts, 620 observed reference surfaces, 48 hashed sources, lock verified; review OK; 9/9 tests OK (missing flag/section exit 2, shortcut edits in both contract groups exit 2, unsupported claim and unknown source exit 2, source hash drift exit 2) | Linux Nix store pi 1.12.0 oracle; contracts frozen for this oracle revision; future oracle findings require dated revision
