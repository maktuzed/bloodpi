---
id: "03"
title: "Build the golden oracle corpus for headless, session, provider, TUI and extension behavior"
priority: P0
status: pending
depends_on: ["G02"]
gate_out: G03
tz: ["§3 FR-01, FR-02, FR-03, FR-04, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-18, FR-19, FR-20; §4 NFR-01, NFR-04, NFR-06, NFR-10"]
scenarios: ["scenarios/03-golden-corpus.feature"]
contracts: ["docs/contracts/oracle.md", "docs/contracts/cli.md", "docs/contracts/rpc.md", "docs/contracts/session-format.md", "docs/contracts/tools.md", "docs/contracts/providers.md", "docs/contracts/extensions-bridge.md", "docs/contracts/tui.md", "docs/contracts/security.md"]
files: ["oracle/corpus/", "scripts/record_corpus.sh", "oracle/manifest.json"]
---

# 03 — Build the golden oracle corpus for headless, session, provider, TUI and extension behavior

## Outcome

A deterministic golden corpus recorded from reference pi 1.12.0 covers CLI, RPC, sessions, tools, provider wire traffic, TUI frames, extensions, packages, MCP/codemode and negative inputs.

## Subtasks

### 03.1 Record headless, session, tool and provider fixtures

- **Bad path -- Fixture depends on live network.** Given a corpus fixture calls a live provider or external network, when the offline corpus replay check runs, then the corpus check exits 2 and names the network-dependent fixture; invariant: every golden fixture replays offline from recorded inputs. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-18, FR-19, FR-20; §4 NFR-01, NFR-04, NFR-06, NFR-10]`
- **Bad path -- Shortcut rejected.** Given fixture output is copied from a hand-written expectation instead of a reference run, when the record headless, session, tool and provider fixtures check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-18, FR-19, FR-20; §4 NFR-01, NFR-04, NFR-06, NFR-10]`
- **Happy path -- Headless, session, tools and provider fixtures recorded.** Given mock local provider servers and clean temp dirs are configured, when record_corpus.sh captures reference outputs and manifest hashes, then all fixtures replay deterministically with matching hashes. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-18, FR-19, FR-20; §4 NFR-01, NFR-04, NFR-06, NFR-10]`

### 03.2 Record TUI frames, extension examples and negative cases

- **Bad path -- Non-deterministic golden frame.** Given a TUI golden contains volatile timestamps, cursor blink or host-specific temp paths, when normalization check runs on the corpus, then the check exits 2 and reports the unstable field; invariant: normalization only strips documented non-deterministic fields. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-18, FR-19, FR-20; §4 NFR-01, NFR-04, NFR-06, NFR-10]`
- **Bad path -- Shortcut rejected.** Given fixture output is copied from a hand-written expectation instead of a reference run, when the record tui frames, extension examples and negative cases check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-18, FR-19, FR-20; §4 NFR-01, NFR-04, NFR-06, NFR-10]`
- **Happy path -- TUI, extension and negative fixtures recorded.** Given fixed terminal size, scripted keys and extension corpus are available, when the recorder captures raw frames and negative error outputs, then all golden frames, error classes and invariants are stored with their manifest revision. `[TZ.md §3 FR-01, FR-02, FR-03, FR-04, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-18, FR-19, FR-20; §4 NFR-01, NFR-04, NFR-06, NFR-10]`

## Exit gate

Gate G03 opens when every scenario in `scenarios/03-golden-corpus.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
