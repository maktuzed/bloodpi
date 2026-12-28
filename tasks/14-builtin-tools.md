---
id: "14"
title: "Implement built-in tools bash, read, edit, write, grep, find and ls"
priority: P0
status: pending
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
