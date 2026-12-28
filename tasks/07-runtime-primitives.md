---
id: "07"
title: "Implement Blood runtime primitives: JSON, filesystem, process and redacted logging"
priority: P0
status: done
depends_on: ["G06"]
gate_out: G07
tz: ["§3 FR-17; §4 NFR-02, NFR-06, NFR-08"]
scenarios: ["scenarios/07-runtime-primitives.feature"]
contracts: ["docs/contracts/cli.md", "docs/contracts/security.md"]
files: ["src/core/json.blood", "src/core/fs.blood", "src/core/process.blood", "src/core/log.blood", "src/core/util.blood", "blood-lint.json"]
---

# 07 — Implement Blood runtime primitives: JSON, filesystem, process and redacted logging

## Outcome

Blood core has tested JSON parsing/serialization, path/filesystem helpers, subprocess execution and secret-redacting logging used by all later core modules.

## Subtasks

### 07.1 JSON parser/serializer and path/fs helpers

- **Bad path -- Malformed JSON accepted or crashes.** Given invalid JSON or a hostile path is passed to the primitive, when the JSON/fs unit check runs, then the primitive returns the structured error class and the check exits 2 for silent acceptance; invariant: malformed input never crashes the process or is accepted as valid. `[TZ.md §3 FR-17; §4 NFR-02, NFR-06, NFR-08]`
- **Bad path -- Shortcut rejected.** Given a primitive hardcodes fixture input instead of parsing real data, when the json parser/serializer and path/fs helpers check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-17; §4 NFR-02, NFR-06, NFR-08]`
- **Happy path -- JSON and filesystem helpers process real inputs.** Given valid and invalid JSON and path fixtures are provided, when the parser/serializer and path helpers run, then valid data round-trips and invalid data returns documented structured errors. `[TZ.md §3 FR-17; §4 NFR-02, NFR-06, NFR-08]`

### 07.2 Process execution and redacted logging

- **Bad path -- Subprocess secrets leak into logs.** Given a canary secret is present in environment, arguments or tool output, when the logging and process check runs, then the check exits 2 and reports the leaked canary; invariant: credentials and secrets never appear in logs or error output. `[TZ.md §3 FR-17; §4 NFR-02, NFR-06, NFR-08]`
- **Bad path -- Shortcut rejected.** Given a primitive hardcodes fixture input instead of parsing real data, when the process execution and redacted logging check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-17; §4 NFR-02, NFR-06, NFR-08]`
- **Happy path -- Subprocess output captured with redaction.** Given a child process prints stdout/stderr and exits with a known code, when the process helper captures output and logs an event, then exit code, streams and redacted log match the contract. `[TZ.md §3 FR-17; §4 NFR-02, NFR-06, NFR-08]`

## Exit gate

Gate G07 opens when every scenario in `scenarios/07-runtime-primitives.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

- rm -rf .blood build && scripts/ci.sh && rm -rf .blood build && scripts/ci.sh && python3 scripts/todo.py validate | P0 WAVE-EXIT PASS twice on clean states: 18 checks passed (build-dev, build-release, blood-check, blood-lint, blood-test, mvp0-demo, oracle-verify, oracle-selftest, corpus-verify, judge-selftest, judge-reference, bench-validate, bench-selftest, contracts-check, contracts-review, contracts-tests, parity-tests, todo-validate); blood-check ok; blood-lint 0 findings; blood-test 23/23 passed (JSON parse/stringify with malformed JSON, invalid UTF-8, depth overflow, duplicate keys and dynamic roundtrips; fs hostile paths, traversal confinement and MemFs bounded read/write/list/remove; process stdout/stderr/nonzero exit, options rejection, timeout, truncation and dynamic children; redacted JSON logs covering env/args/output/errors, headers, auth URLs, query params, assignments and planted canaries); deterministic report build/p0/ci-report.json sha256 37640a7d6380a38d81ae8d335455cf47701f61326238441371edbcaf7d9d0e4d identical on both clean passes; planted bad paths exit 2: malformed JSON accepted -> blood-test naming malformed JSON never accepted; hardcoded fs/process output -> forbidden shortcut detected: blood-test; canary leak -> blood-test naming leaked canary; validate OK | Linux Nix Blood 0.0.25 offline toolchain; runtime modules src/core/json.blood, src/core/fs.blood, src/core/process.blood, src/core/log.blood, src/core/util.blood are library primitives not yet wired into scaffold main, so blood-lint.json allow list carries unwired_export until later tasks consume them; tests use local /bin/sh children, MemFs and offline checks only; timeout test kills a child after 20ms; no network used
