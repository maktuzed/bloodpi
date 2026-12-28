---
id: "30"
title: "Run the extension corpus: pi-kit, upstream examples, synthetic API matrix and failures"
priority: P0
status: pending
depends_on: ["G29"]
gate_out: G30
tz: ["§3 FR-14, FR-11, FR-12, FR-13; §4 NFR-01, NFR-02, NFR-07, NFR-10"]
scenarios: ["scenarios/30-extension-corpus.feature"]
contracts: ["docs/contracts/extensions-bridge.md", "docs/contracts/oracle.md", "docs/contracts/security.md"]
files: ["tests/extensions/corpus/", "tests/extensions/pi_kit/"]
---

# 30 — Run the extension corpus: pi-kit, upstream examples, synthetic API matrix and failures

## Outcome

The full extension corpus passes: pi-kit's six extensions, upstream examples, synthetic API matrix and failure/crash/timeout cases match reference with extensions unmodified.

## Subtasks

### 30.1 pi-kit and upstream examples unmodified

- **Bad path -- Any extension needs edits or shows a behavior diff.** Given pi-kit or an upstream example extension is loaded from its unmodified source, when the extension corpus check runs, then it exits 2 if source hashes differ from the frozen copy or any event/tool/command differs; invariant: extensions run byte-for-byte unmodified and match reference behavior. `[TZ.md §3 FR-14, FR-11, FR-12, FR-13; §4 NFR-01, NFR-02, NFR-07, NFR-10]`
- **Bad path -- Shortcut rejected.** Given the corpus skips failing cases or silently patches extensions in a temp copy, when the pi-kit and upstream examples unmodified check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-14, FR-11, FR-12, FR-13; §4 NFR-01, NFR-02, NFR-07, NFR-10]`
- **Happy path -- pi-kit and upstream extensions pass unmodified.** Given frozen unmodified copies of pi-kit and upstream examples exist, when Blood and reference run each extension with recorded inputs, then source hashes, events, tools, commands and outputs match the oracle. `[TZ.md §3 FR-14, FR-11, FR-12, FR-13; §4 NFR-01, NFR-02, NFR-07, NFR-10]`

### 30.2 Synthetic API, failure, crash and timeout corpus

- **Bad path -- Host crash corrupts session or diagnostic differs.** Given a synthetic extension throws, crashes the host, hangs past timeout or returns invalid data, when the failure corpus check runs, then it exits 2 on session corruption, leaked process, core crash or wrong diagnostic; invariant: host failures never corrupt core/session and diagnostics match reference. `[TZ.md §3 FR-14, FR-11, FR-12, FR-13; §4 NFR-01, NFR-02, NFR-07, NFR-10]`
- **Bad path -- Shortcut rejected.** Given the corpus skips failing cases or silently patches extensions in a temp copy, when the synthetic api, failure, crash and timeout corpus check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-14, FR-11, FR-12, FR-13; §4 NFR-01, NFR-02, NFR-07, NFR-10]`
- **Happy path -- Synthetic failures and crash isolation match.** Given failure-injection extensions and reference transcripts exist, when Blood runs each failure case and inspects session/host state, then diagnostics, isolation and post-failure session bytes match the oracle. `[TZ.md §3 FR-14, FR-11, FR-12, FR-13; §4 NFR-01, NFR-02, NFR-07, NFR-10]`

## Exit gate

Gate G30 opens when every scenario in `scenarios/30-extension-corpus.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
