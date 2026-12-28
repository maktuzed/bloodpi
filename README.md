# bloodpi

> [!IMPORTANT]
> Clean-room native rewrite of **pi 1.12.0** in [Blood](https://github.com/anomalyco/blood) 0.0.25.
> **Drop-in CLI, RPC, session, provider, tool, TUI and extension parity** · **Pure-Blood core mode** · **Frozen pi 1.12.0 oracle.**

## Contents

- [Progress](#progress)
- [Fixing pi's Birth Defects](#fixing-pis-birth-defects)
- [Modules](#modules)
- [Provider Parity](#provider-parity)
- [Verification Snapshot](#verification-snapshot)
- [Bench Highlights](#bench-highlights)
- [Quick Start](#quick-start)
- [Offline Build and Write Confinement](#offline-build-and-write-confinement)
- [Layout](#layout)
- [Constraints](#constraints)

---

## Introduction

**bloodpi** replaces the `pi` 1.12.0 coding-agent core with a native Blood implementation while keeping byte-compatible CLI, JSONL RPC, session files, settings, models, resources, tools, provider behavior, TUI and the unmodified TypeScript extension host.

The authoritative requirements live in `TZ.md`; the task plan is `TODO.md` and `tasks/`; frozen interface contracts are in `docs/contracts/`. Every compatibility claim is checked against the frozen `pi 1.12.0` oracle and recorded fixtures, never against hand-written expectations or live network providers.

---

## Progress

> [!NOTE]
> Measured from the tracker and offline gates at commit `205cb14` (task 11 done).
> **11 / 40 tasks done (27.5%)** · **G01–G11 closed** · **P0 complete (6/6)** · **P1 active (5/11, next task 12)** · **59 / 59 Blood tests** · **0 lint findings.**

The `build/release/bloodpi` scaffold currently exposes `--version` and `--help`; the core, session, config and OpenAI provider modules completed through task 11 are library-level and are wired into the CLI, agent loop and RPC server in tasks 12–15.

### Stage Progress

| Stage | Scope | Tasks | Done | Completion | Gates | Status |
|---|---|---:|---:|---:|---|---|
| **P0** | Foundation: oracle, contracts, corpus, judge, bench, scaffold | 6 | 6 | 100% | G01–G06 | **Done (MVP-0)** |
| **P1** | Headless core: primitives, HTTP/TLS/SSE, sessions, config, providers, loop, tools, CLI/RPC | 11 | 5 | 45.5% | G07–G17 | **Active — next task 12** |
| **P2** | Interactive TUI parity | 7 | 0 | 0% | G18–G24 | Pending |
| **P3** | Extensions, packages, MCP and codemode | 8 | 0 | 0% | G25–G32 | Pending |
| **P4** | Extended providers, hardening, platform adapters and cutover | 8 | 0 | 0% | G33–G40 | Pending |
| **Total** | **Full drop-in parity with pi 1.12.0** | **40** | **11** | **27.5%** | **G01–G40** | **In progress** |

### Completed Gates

| Gate | Task | Delivered | Evidence |
|---|---|---|---|
| G01 | 01 | Frozen pi 1.12.0 oracle and deterministic probe | 6 SHA-256 hashes; 2 identical isolated probe runs |
| G02 | 02 | Frozen CLI, RPC, session, tools, provider, extension, TUI, perf and security contracts | 11 contracts, 620 observed surfaces, 48 hashed sources |
| G03 | 03 | Golden oracle corpus and offline replay | 16 fixtures across 12 categories, revision `bloodpi-corpus-1` |
| G04 | 04 | Deterministic parity judge and planted-failure self-tests | Normalized compare, drift checks and live reference candidate |
| G05 | 05 | Honest same-host bench gate and baseline | 7 metrics, median of 5 runs, planted-slow exits 2 |
| G06 | 06 | Blood workspace, offline two-tier build and WAVE-EXIT P0 | 18 checks pass; deterministic report `build/p0/ci-report.json` |
| G07 | 07 | Runtime primitives: JSON, filesystem, process, log, redaction and utilities | 22 core tests, `blood-lint` 0 findings |
| G08 | 08 | HTTP/TLS/SSE streaming PoC against a loopback mock provider | 14 transport/PoC tests; abort and disconnect cleanup verified |
| G09 | 09 | Session JSONL store, migrations, branch tree, fork and durable writes | 11 session/JSONL tests; golden round-trip and rollback safety |
| G10 | 10 | Settings, models, credentials, resources and project context | 8 config tests; 23 planted mutations caught |
| G11 | 11 | OpenAI Chat Completions and Responses transports | 3 provider tests; 16 golden scenarios; 27 planted mutations caught |

---

## Fixing pi's Birth Defects

| Problem in reference pi 1.12.0 | Target Fix in bloodpi |
|---|---|
| Pure-core modes still pay Node runtime startup and RSS | Native Blood core; Node is never spawned in pure core mode (`FR-17`, `NFR-03`) |
| Compatibility facts can drift across prose and manual spot checks | Frozen pi 1.12.0 oracle, recorded corpus and deterministic parity judge (`FR-01`, `FR-20`) |
| Benchmarks risk comparing different hosts or workloads | Same-host median-of-5 bench gate with explicit ratios and planted-slow exit 2 (`NFR-03`, `NFR-04`) |
| Extensions, npm packages, MCP and codemode require the Node ecosystem | Blood owns core and session state; unmodified Node host runs only extension mode over authenticated local RPC (`D1`, `FR-11`, `FR-13`) |
| Provider, session, CLI/RPC or TUI drift breaks safe rollback | Shared formats plus golden wire/event/frame fixtures and bad-path gates (`FR-04`, `FR-07`, `FR-10`, `NFR-10`) |

---

## Modules

> [!NOTE]
> `Done` means implemented, committed and verified by the owning task gate and the offline CI suite. `Pending` work is listed with its task so progress is visible without overstating parity. Shared suites are counted once in the summary rows.

### 1. Runtime, Transport & Scaffold

| Module | Task | Tests | Status | Description |
|---|---|---:|---|---|
| `src/main.blood` | 06 | 1 | Done | Scaffold entry (`--version`, `--help`) |
| `src/core/json.blood` | 07 | 4 | Done | Strict JSON parser/writer, escapes, UTF-8 and depth errors |
| `src/core/fs.blood` | 07 | 4 | Done | Path normalization, confined helpers and filesystem errors |
| `src/core/process.blood` | 07 | 5 | Done | Subprocess capture, exit codes, timeout and redaction |
| `src/core/log.blood` | 07 | 3 | Done | Structured JSON logging with canary redaction |
| `src/core/util.blood` | 07 | 6 | Done | Redactor, credentials scrubbing, encoding and helpers |
| `src/core/http.blood` | 08 | 3 | Done | HTTP/1.1 framing, header/body limits and injection rejection |
| `src/core/sse.blood` | 08 | 3 | Done | Incremental SSE parser with CRLF, comments and chunk splits |
| `src/core/tls.blood` | 08 | 1 | Done | TLS through Blood-owned `openssl s_client`, CA and timeouts |
| `src/poc/provider_stream.blood` | 08 | 7 | Done | Loopback streaming POC with abort, disconnect and cleanup |
| **Runtime, Transport & Scaffold** | **06–08** | **37** | **Done** | **Core primitives and streaming transport** |

### 2. Session, Config & Providers

| Module | Task | Tests | Status | Description |
|---|---|---:|---|---|
| `src/core/jsonl.blood` | 09 | 1 | Done | Strict JSONL parser with blank-line and diagnostic handling |
| `src/core/session.blood` | 09 | 10 | Done | Session entries, migrations, labels, tree, fork and durability |
| `src/core/config.blood` | 10 | 8 shared | Done | Layered settings, project trust, defaults and migration |
| `src/core/models.blood` | 10 | 8 shared | Done | Models parsing, overrides, aliases, scope and thinking levels |
| `src/core/credentials.blood` | 10 | 8 shared | Done | Runtime/auth/models/env precedence, hashes and headers |
| `src/core/resources.blood` | 10 | 8 shared | Done | AGENTS precedence, skills, prompt templates, themes and context |
| `src/providers/openai.blood` | 11 | 3 shared | Done | OpenAI Chat Completions wire requests, SSE, tools, images and costs |
| `src/providers/openai_responses.blood` | 11 | 3 shared | Done | OpenAI Responses wire requests, reasoning, SSE, tool calls and costs |
| **Session, Config & Providers** | **09–11** | **22 distinct** | **Done** | **State, configuration and OpenAI transports** |

### 3. Headless Agent, Tools & CLI/RPC

| Module / Capability | Task | Tests | Status | Description |
|---|---|---:|---|---|
| Anthropic Messages and Gemini transports | 12 | — | Next | Core provider parity with recorded wire/event fixtures |
| Agent loop: turns, tool execution, steering, abort, retries, compaction | 13 | — | Pending | Streaming turn state machine and reference retry rules |
| Built-in tools: bash, read, edit, write, grep, find, ls | 14 | — | Pending | Tool schemas, truncation, images, exit codes and timeouts |
| CLI, headless `-p`, JSON mode and JSONL RPC server | 15 | — | Pending | Reference flags, streams, correlation, errors and abort |
| Core parity corpus, benchmark and RETRO-1 | 16 | — | Pending | Full core fixtures and benchmark evidence |
| WAVE-EXIT P1 | 17 | — | Pending | End-to-end headless MVP-1 gate |
| **Headless MVP-1** | **12–17** | **—** | **Pending** | **Remaining P1 after task 11** |

### 4. TUI

| Module / Capability | Task | Tests | Status | Description |
|---|---|---:|---|---|
| TUI primitives: screen buffer, raw input, diff renderer, resize | 18 | — | Pending | Terminal state foundation |
| Prompt editor, keybindings, autocomplete, slash commands | 19 | — | Pending | Reference editing behavior |
| Conversation rendering: markdown, highlight, diff, tool, thinking | 20 | — | Pending | Golden frame rendering |
| Layouts, sidebar/sessions, overlays, settings panels, themes | 21 | — | Pending | Interactive shell |
| Fullscreen, terminal modes, clipboard, session picker | 22 | — | Pending | Terminal integrations |
| TUI parity corpus, frame benchmark and RETRO-2 | 23 | — | Pending | TUI parity evidence |
| WAVE-EXIT P2 | 24 | — | Pending | Interactive MVP-2 gate |
| **Interactive TUI (MVP-2)** | **18–24** | **—** | **Pending** | **Stage P2** |

### 5. Extensions, Packages, MCP & Codemode

| Module / Capability | Task | Tests | Status | Description |
|---|---|---:|---|---|
| Node compatibility host PoC over authenticated RPC | 25 | — | Pending | Unmodified TypeScript extension lifecycle |
| Full extension API bridge: hooks, events, tools, commands, providers, ctx | 26 | — | Pending | Compatibility transport only; no forked semantics |
| Custom extension UI rendering and extension UI RPC | 27 | — | Pending | Component frames and modal lifecycle |
| Packages and resources: git/npm, settings packages, skills, prompts | 28 | — | Pending | Shared package/resource discovery |
| MCP and codemode compatibility | 29 | — | Pending | Unmodified upstream packages through host |
| Extension corpus: pi-kit, upstream examples, API matrix, failures | 30 | — | Pending | Integration corpus |
| Extension parity, bench and RETRO-3 | 31 | — | Pending | Extension evidence |
| WAVE-EXIT P3 | 32 | — | Pending | Drop-in MVP-3 gate |
| **Extensions & Ecosystem (MVP-3)** | **25–32** | **—** | **Pending** | **Stage P3** |

### 6. Extended Providers, Hardening & Cutover

| Module / Capability | Task | Tests | Status | Description |
|---|---|---:|---|---|
| Extended providers: Bedrock, Azure, Vertex, catalog/discovery | 33 | — | Pending | Extended provider transports and auth |
| OAuth, subscriptions, failure, retry and idle edge parity | 34 | — | Pending | Provider failure matrix |
| Compaction and long-session edge compatibility | 35 | — | Pending | Large session edge behavior |
| Linux, macOS and Windows platform adapters | 36 | — | Pending | Cross-platform parity |
| Full oracle corpus, fuzz and negative/long-run suite | 37 | — | Pending | Hardening corpus |
| Performance hardening, PGO/LTO release build and strict bench gate | 38 | — | Pending | NFR-03 budget enforcement |
| Migration, rollback, launcher, documentation sync and pi-kit session | 39 | — | Pending | Rollback evidence |
| WAVE-EXIT P4 | 40 | — | Pending | Final audit and cutover |
| **Hardening & Cutover** | **33–40** | **—** | **Pending** | **Stage P4** |

---

## Provider Parity

> [!NOTE]
> Parity percentages below are **recorded fixture parity** against frozen pi 1.12.0 captures for the listed task. Each scenario validates the exact HTTP method, path, selected headers and request body through a loopback mock provider, then compares emitted events, message content, usage and cost byte-for-byte with the reference golden.

| Provider / Transport | Task | Fixtures | Fixture parity | Status |
|---|---|---:|---:|---|
| OpenAI Chat Completions (`/chat/completions`) | 11 | 9 / 9 | 100% | **Done** |
| OpenAI Responses (`/responses`) | 11 | 7 / 7 | 100% | **Done** |
| Anthropic Messages | 12 | 0 | — | **Next** |
| Gemini | 12 | 0 | — | **Next** |
| Bedrock, Azure, Vertex and catalog/discovery | 33 | — | — | Pending |
| OAuth, subscriptions, retry and failure edges | 34 | — | — | Pending |

**Covered OpenAI scenarios:** text, image, history with tool-result image, reasoning with tools, fragmented/truncated/malformed tool arguments, HTTP 401/429, content filter, malformed SSE, missing finish reason, missing terminal event, stream error event, unfinished tool call and incomplete length.

---

## Verification Snapshot

| Gate | Command | Observed |
|---|---|---|
| WAVE-EXIT P0 | `scripts/ci.sh` | **18 / 18 checks pass**; 16 fixtures across 12 categories |
| Blood check | `blood-0.0.25 --db .blood/db --frozen check` | `ok: check` |
| Blood lint | `blood-0.0.25 --db .blood/db --frozen lint` | `ok: 0 lint findings` |
| Blood tests | `blood-0.0.25 --db .blood/db --frozen test` | **59 / 59** picked and passed |
| Provider fixtures | `python3 tests/providers/openai/check_provider_gate.py --check-fixtures` | **16 / 16** scenarios matched wire and events |
| Provider gate self-test | `python3 tests/providers/openai/check_provider_gate.py --selftest` | Exit 2 forbidden shortcut on tampered goldens, fixtures, oracle, hardcoded tokens or missing protocol surface |
| Task 11 planted mutations | Source + gate mutation suite (evidence in `tasks/11-providers-openai.md`) | **27 / 27** caught; exit 2 names the mismatched field or forbidden shortcut |
| Deterministic report | `sha256sum build/p0/ci-report.json` | `37640a7d6380a38d81ae8d335455cf47701f61326238441371edbcaf7d9d0e4d` (identical on two clean passes) |
| Tracker validation | `python3 scripts/todo.py validate` | `Valid TZ, TODO, task files, scenarios, contracts, card and ledger.` |

---

## Bench Highlights

> [!NOTE]
> Baseline recorded in task 05 from frozen **reference pi 1.12.0** on Linux/x86_64, same-host **median of 5 runs** with 1 warmup (`bench/baseline.json`). **bloodpi candidate measurements are not implemented yet** — core and TUI benchmarks close in tasks 16 and 38. Thresholds are the NFR-03 ratios enforced by `scripts/bench_gate.py`.

| Metric | Reference pi 1.12.0 | Threshold | Target | bloodpi | Status |
|---|---:|---:|---:|---:|---|
| Core-only cold start | 264.4803 ms | 0.25× | ≤ 66.1201 ms | — | Pending (task 16/38) |
| RSS | 116,028 KiB | 0.5× | ≤ 58,014 KiB | — | Pending (task 16/38) |
| Session load/parse | 264.6719 ms | 0.25× | ≤ 66.1680 ms | — | Pending (task 16/38) |
| Agent-loop overhead | 315.0178 ms | 0.5× | ≤ 157.5089 ms | — | Pending (task 16/38) |
| TUI p95 frame | 1.8802 ms | 0.5× | ≤ 0.9401 ms | — | Pending (task 23/38) |
| Extension-host mode | 4426.5459 ms | 1.0× | ≤ 4426.5459 ms | — | Pending (task 25/38) |
| Shutdown | 101.838 ms | 1.0× | ≤ 101.838 ms | — | Pending (task 16/38) |

---

## Quick Start

The offline Blood toolchain (`blood-0.0.25`) is required; builds and tests never download toolchains or packages.

```sh
scripts/build.sh dev        # fast unoptimized scaffold -> build/dev/bloodpi
scripts/build.sh release    # optimized scaffold      -> build/release/bloodpi
scripts/build.sh            # builds both modes
build/release/bloodpi --version   # bloodpi 0.0.0-p0

scripts/ci.sh               # full offline P0 / WAVE-EXIT gate
python3 scripts/todo.py status
python3 scripts/todo.py next

python3 tests/providers/openai/check_provider_gate.py
python3 tests/providers/openai/check_provider_gate.py --check-fixtures
```

The Blood package manifest is `package.blood`; the entry module is `src/main.blood`. Core modules live under `src/core/`, provider transports under `src/providers/`, and tests under `tests/`.

---

## Offline Build and Write Confinement

`scripts/build.sh` requires the locally installed `blood-0.0.25` toolchain (override with `BLOOD_BIN`) and never downloads toolchains, packages or other inputs. Build state and compiler caches are confined to `.blood/` inside the workspace (`BLOOD_DB`, `HOME`, `TMPDIR`, `BLOOD_OBJ_CACHE=off`) and artifacts go to `build/` unless an in-workspace `--out` is passed. It exits 2 naming the missing offline dependency or forbidden output path when:

- the Blood 0.0.25 binary is missing or the wrong version;
- an output path escapes the workspace (including through a symlink);
- an output path points into the frozen `oracle/` tree;
- the toolchain reports a network/toolchain dependency during the build.

`--out PATH` is accepted for a single `dev` or `release` mode; `all` builds the two default artifacts. Both modes are built with `--frozen` and `--db` pointing inside the workspace.

---

## P0 Deterministic CI Gate

`scripts/ci.sh` is the blocking WAVE-EXIT P0 gate. It runs offline and checks:

- workspace completeness: frozen oracle manifest and probe, all 16 corpus fixtures with checksums and categories, bench baseline/corpus/session/probes, contract lock/references/tests, scripts, scaffold manifest and source;
- two-tier offline scaffold build (`dev` and `release`);
- `blood check`, `blood lint` and `blood test` on the workspace;
- the MVP-0 demo (`--version` on both artifacts and `--help` on release);
- oracle verification and oracle self-tests;
- full golden corpus offline replay verification;
- parity judge self-tests and the live reference candidate across all 16 fixtures;
- bench baseline validation and planted-slow/checksum self-tests;
- contract completeness/review checks and tests, parity unit tests and `todo.py validate`.

The gate fails closed with exit 2 if any required fixture, artifact or check is missing, corrupt, skipped (`--skip`, `--fixture-skip`, or the corresponding `BLOODPI_CI_*`/`CI_*` environment variables) or fails. It also pins the frozen oracle tree and `scripts/build.sh`; tampering with either, or with a golden fixture checksum, exits 2 with `forbidden shortcut` naming the changed artifact. `scripts/build.sh` defends the oracle tree the same way before and after each build, and rejects output paths that escape the workspace or enter `oracle/` with `forbidden shortcut`/`forbidden output path`. A passing run prints human and machine-readable summaries and writes the deterministic stage report to `build/p0/ci-report.json`:

```sh
scripts/ci.sh
make ci
```

---

## Layout

| Path | Purpose |
|---|---|
| `package.blood`, `src/main.blood` | Blood package manifest and scaffold entry |
| `src/core/` | Runtime primitives, HTTP/TLS/SSE, session JSONL, config, models, credentials and resources |
| `src/providers/` | OpenAI Chat Completions and Responses transports |
| `Makefile`, `flake.nix`, `scripts/build.sh` | Offline dev/release builds and clean targets |
| `scripts/ci.sh` | Deterministic P0 WAVE-EXIT gate and stage report |
| `oracle/` | Frozen `pi 1.12.0` manifest, oracle harness and 16-fixture golden corpus |
| `scripts/parity_judge.py` | Deterministic fixture/normalization comparator and self-tests |
| `scripts/bench_gate.py`, `bench/` | Same-host benchmark baseline, thresholds and planted-slow gate |
| `docs/contracts/` | Frozen CLI, RPC, session, tools, providers, extension, TUI, perf, security and RDD contracts |
| `tests/`, `oracle/tests/`, `oracle/corpus/tests/` | Blood tests, OpenAI fixtures/goldens/gate, session/config gates, parity tests and harness/generator/judge tests |

---

## Constraints

- The reference `pi 1.12.0` install and its oracle fixtures are read-only; no fixture, golden output or scenario is weakened to make a candidate pass.
- Gates use loopback mock providers only and perform no external network calls.
- The Node runtime is allowed only as the compatibility host for unmodified TypeScript extensions, npm packages, MCP and codemode, never in pure core mode.
- Session, settings and package formats stay byte-compatible with `pi` so switching between `bloodpi` and reference `pi` is the rollback mechanism.
