---
id: "14"
title: "Implement built-in tools bash, read, edit, write, grep, find and ls"
priority: P0
status: done
depends_on: ["G13"]
gate_out: G14
tz: ["§3 FR-06, FR-17; §4 NFR-01, NFR-02, NFR-05, NFR-06"]
scenarios: ["scenarios/14-builtin-tools.feature"]
contracts: ["docs/contracts/tools.md", "docs/contracts/security.md"]
files: ["src/tools/", "tests/tools/"]
---

# 14 — Implement built-in tools bash, read, edit, write, grep, find and ls

## Outcome

Built-in tools reproduce reference behavior for bash, read, edit, write, grep, find and ls including truncation, image reads, exit codes, cwd/environment, safety failures and atomic file mutations.

## Subtasks

### 14.1 bash, read, image and truncation parity

- **Bad path -- Truncation or image read differs from reference.** Given a fixture has very large stdout, non-zero exit, timeout or an image file passed to read, when the tool parity check runs, then it exits 2 on truncation marker, image block or exit-code mismatch; invariant: large outputs and images preserve reference format and limits. `[TZ.md §3 FR-06, FR-17; §4 NFR-01, NFR-02, NFR-05, NFR-06]`
- **Bad path -- Shortcut rejected.** Given a tool returns canned output from a fixture instead of executing the real operation, when the bash, read, image and truncation parity check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-06, FR-17; §4 NFR-01, NFR-02, NFR-05, NFR-06]`
- **Happy path -- bash, read, image and truncation fixtures pass.** Given a temp workspace with text, binary/image and large-output fixtures exists, when Blood executes the tools on the real workspace, then tool outputs, image blocks and diagnostics match the oracle. `[TZ.md §3 FR-06, FR-17; §4 NFR-01, NFR-02, NFR-05, NFR-06]`

### 14.2 edit, write, grep, find, ls semantics and safety

- **Bad path -- Failed edit/write mutates the target.** Given an edit precondition fails or a write hits a read-only target, when the file-state safety check runs, then it exits 2 if the target changed or a partial file exists, and returns the reference error; invariant: failed mutations leave files byte-identical to before. `[TZ.md §3 FR-06, FR-17; §4 NFR-01, NFR-02, NFR-05, NFR-06]`
- **Bad path -- Shortcut rejected.** Given a tool returns canned output from a fixture instead of executing the real operation, when the edit, write, grep, find, ls semantics and safety check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-06, FR-17; §4 NFR-01, NFR-02, NFR-05, NFR-06]`
- **Happy path -- edit, write, grep, find and ls match reference.** Given workspace fixtures with mutable, read-only and nested files exist, when Blood runs edit/write/grep/find/ls, then outputs, exit codes, file contents and permission errors match the oracle. `[TZ.md §3 FR-06, FR-17; §4 NFR-01, NFR-02, NFR-05, NFR-06]`

## Exit gate

Gate G14 opens when every scenario in `scenarios/14-builtin-tools.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence


Pending (task not started).
- `rm -rf .blood build && scripts/ci.sh && rm -rf .blood build && scripts/ci.sh && python3 tests/tools/check_tools_gate.py --check-fixtures && python3 tests/tools/check_tools_gate.py --selftest && python3 scripts/todo.py --root "$PWD" validate` | P0 WAVE-EXIT PASS twice on clean states: 18 checks passed (build-dev, build-release, blood-check, blood-lint, blood-test, mvp0-demo, oracle-verify, oracle-selftest, corpus-verify, judge-selftest, judge-reference, bench-validate, bench-selftest, contracts-check, contracts-review, contracts-tests, parity-tests, todo-validate); blood-check ok; blood-lint 0 findings; blood-test 67/67 passed including 4 new tools tests; deterministic report build/p0/ci-report.json sha256 37640a7d6380a38d81ae8d335455cf47701f61326238441371edbcaf7d9d0e4d identical on both clean passes; tools fixture check OK: 75 real-workspace cases matched golden content blocks, details, structuredContent, isError, error texts, truncation markers, image blocks, temp-log artifacts (mode 600/size/sha256) and workspace state across bash/read/edit/write/grep/find/ls; tools gate selftest OK proving exit 2 forbidden shortcut on tampered, extra, missing or noncanonical fixtures/goldens, oracle tools fixture missing/hash drift, hardcoded fixture tokens, missing markers/modules, truncation marker/image/exit-code/artifact mismatches, failed edit target mutation and partial files; 10 planted runtime mutations all caught with exit 2 and source restored byte-identical; todo.py validate OK | Linux Nix Blood 0.0.26 offline toolchain; tools are library-level under src/tools with registry entry point not yet wired into CLI/RPC or agent loop (task 15); Windows powershell and codemode/tool_search remain later tasks; reference goldens/fixtures captured from Pi 1.12.0 via capture_reference.mjs, untouched and protected by tests/tools/fixtures/MANIFEST.sha256 and tests/tools/golden/MANIFEST.sha256 with oracle corpus tools fixture hash verified; bash temp logs use pi-bash prefix and artifacts are metadata-captured inside the test process; no live network used; grep/find invoke the same rg/fd tools as reference; 1MB structured output cap covered by real bash test

