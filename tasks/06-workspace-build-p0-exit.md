---
id: "06"
title: "Create the Blood workspace scaffold, offline build system and WAVE-EXIT P0"
priority: P0
status: done
depends_on: ["G05"]
gate_out: G06
tz: ["§3 FR-01, FR-17, FR-20; §4 NFR-02, NFR-08, NFR-09, NFR-10, NFR-12"]
scenarios: ["scenarios/06-workspace-build-p0-exit.feature"]
contracts: ["docs/contracts/rdd-artifacts.md", "docs/contracts/oracle.md", "docs/contracts/perf.md"]
files: ["Makefile", "flake.nix", ".gitignore", "README.md", "package.blood", "src/main.blood", "scripts/build.sh", "scripts/ci.sh"]
---

# 06 — Create the Blood workspace scaffold, offline build system and WAVE-EXIT P0

## Outcome

The bloodpi workspace builds a Blood binary in fast dev and release modes offline, exposes deterministic CI hooks for oracle/judge/bench, and closes stage P0 with MVP-0 and gate G06.

## Subtasks

### 06.1 Blood project scaffold and two-tier offline build

- **Bad path -- Build needs network or writes outside workspace.** Given the build is run in an offline environment or checks write paths, when scripts/build.sh runs, then the build exits 2 naming the missing offline dependency or forbidden output path; invariant: dev/release builds are offline and remain inside the workspace. `[TZ.md §3 FR-01, FR-17, FR-20; §4 NFR-02, NFR-08, NFR-09, NFR-10, NFR-12]`
- **Bad path -- Shortcut rejected.** Given the build script writes outside bloodpi or edits the oracle, when the blood project scaffold and two-tier offline build check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01, FR-17, FR-20; §4 NFR-02, NFR-08, NFR-09, NFR-10, NFR-12]`
- **Happy path -- Blood scaffold builds in dev and release modes.** Given Blood 0.0.25 toolchain is installed locally, when scripts/build.sh builds the scaffold binary in both modes, then both builds exit 0 and produce the expected binary artifacts. `[TZ.md §3 FR-01, FR-17, FR-20; §4 NFR-02, NFR-08, NFR-09, NFR-10, NFR-12]`

### 06.2 CI harness and P0 WAVE-EXIT gate

- **Bad path -- Gate passes on a partial corpus.** Given a required oracle, judge or bench fixture is skipped, when WAVE-EXIT P0 runs, then the gate exits 2 and lists the missing fixture or check; invariant: stage exit covers the whole P0 corpus and fails closed. `[TZ.md §3 FR-01, FR-17, FR-20; §4 NFR-02, NFR-08, NFR-09, NFR-10, NFR-12]`
- **Bad path -- Shortcut rejected.** Given the build script writes outside bloodpi or edits the oracle, when the ci harness and p0 wave-exit gate check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01, FR-17, FR-20; §4 NFR-02, NFR-08, NFR-09, NFR-10, NFR-12]`
- **Happy path -- P0 gate passes with MVP-0 evidence.** Given the full P0 oracle corpus, judge and bench baseline exist, when scripts/ci.sh runs all P0 checks and records the stage result, then all checks pass, MVP-0 demo runs, and G06 opens. `[TZ.md §3 FR-01, FR-17, FR-20; §4 NFR-02, NFR-08, NFR-09, NFR-10, NFR-12]`

## Exit gate

Gate G06 opens when every scenario in `scenarios/06-workspace-build-p0-exit.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

- `scripts/ci.sh && (cd /tmp && /home/anonymous/Projects/bloodpi/scripts/ci.sh) && python3 scripts/todo.py validate` | P0 WAVE-EXIT PASS: 18 checks passed (build-dev, build-release, blood-check, blood-lint, blood-test, mvp0-demo, oracle-verify, oracle-selftest, corpus-verify, judge-selftest, judge-reference, bench-validate, bench-selftest, contracts-check, contracts-review, contracts-tests, parity-tests, todo-validate), 16 fixtures across 12 categories, MVP-0 demo bloodpi 0.0.0-p0; deterministic stage report build/p0/ci-report.json sha256 37640a7d6380a38d81ae8d335455cf47701f61326238441371edbcaf7d9d0e4d identical on two clean passes; bad paths exit 2: missing/wrong blood or fake network failure -> missing offline dependency, outside/oracle/symlink output -> forbidden output path and forbidden shortcut, missing/corrupt fixture, missing bench baseline, skipped checks args/env, oracle or scripts/build.sh tamper -> forbidden shortcut/listed missing; build wrote no files outside workspace; validate OK | Linux Nix Blood 0.0.25 with dev/release scaffold binaries 452856B/145416B; P0 binary is schema 1 scaffold implementing only --version/--help; runtime features begin in task 07; P0 gate pins the frozen oracle tree and scripts/build.sh sha256
