# TZ — bloodpi: Native Rewrite of the pi 1.12.0 Core in Blood

## 1. Purpose and scope

`bloodpi` is a clean-room native replacement of the `pi` coding-agent core (`@earendil-works/pi-coding-agent` 1.12.0, Node 22 reference) written in Blood 0.0.26. The target result is a drop-in replacement with full compatibility: the same CLI and RPC protocols, session files, settings, models, resources, tools, provider behavior, TUI, packages and extensions, verified against a frozen reference oracle.

The compatibility boundary follows the bloodmacs pattern: Blood owns the native core, while an unmodified Node compatibility host executes user TypeScript extensions, npm dependencies, MCP clients and codemode. The host speaks a local authenticated RPC bridge to the Blood core and never owns canonical session or agent state.

Non-goals: rewriting arbitrary TypeScript/npm extension execution or QuickJS-WASI in Blood; modifying reference `pi` or `pi-kit`; inventing new session/config formats; promising 100x end-to-end LLM-bound latency; supporting platforms or features that the reference does not support.

## 2. Architecture

### 2.1 Components and state ownership

| Component | Responsibility | Canonical state owned |
|---|---|---|
| Blood core (`bloodpi`) | CLI, JSONL RPC server, agent loop, sessions, compaction, built-in tools, provider transports, config/models/resources, TUI, parity gate hooks | Session files, agent event stream, tool execution, config view, TUI screen state |
| Compatibility host (unmodified Node runtime + upstream TS packages) | Extension loading/events/tools/commands/providers/context UI, npm package runtime, MCP client, codemode QuickJS-WASI | Process-local extension state only; no direct session/config writes |
| Frozen reference oracle (`pi 1.12.0`) | Behavior source of truth and rollback target; immutable install and recorded fixtures | Read-only oracle snapshots and golden outputs |
| Oracle corpus and parity judge | Golden fixtures for CLI/RPC/sessions/tools/providers/TUI/extensions/negatives; deterministic compare with exit 2 on drift | Fixture manifests and judge reports |
| Bench gate | Same-host reference vs candidate measurements, planted-slow self-test, threshold enforcement | Benchmark baseline and measured reports |

### 2.2 Decisions (ADR-style)

- **D1 — Split core and host.** Blood implements the core; the existing Node runtime with unmodified upstream TS packages implements extensions/npm/MCP/codemode. Rejected: pure-Blood JS/npm runtime (not feasible without embedding a JS engine and recreating npm), and Node-only client with a thin Blood sidecar (does not remove Node from core latency/RSS and fails pure-core mode).
- **D2 — Freeze the reference.** Compatibility is defined by pi 1.12.0 and a recorded golden corpus, not by prose or hand-written mocks. Rejected: relying on upstream tests alone (not shipped in the installed package) and manual spot checks.
- **D3 — Shared formats and shared directories.** Session JSONL, RPC JSONL, settings/models JSON, packages, skills, prompts, themes and keybindings stay byte-compatible and live in the same `~/.pi` trees; rollback runs reference pi on the same files. Rejected: a new format with migration (breaks in-place rollback and extensions).
- **D4 — Honest split performance budgets.** Core-only mode must beat the reference substantially; extension-host mode is bounded by unchanged Node and gets a separate no-regression budget. Rejected: one blended promise or 100x end-to-end claims.
- **D5 — Risk-first waves.** P0 retires oracle/bench risks; P1 retires Blood HTTP/TLS/SSE and validates a usable headless MVP; P2 delivers the TUI; P3 delivers unmodified extensions/packages/MCP/codemode; P4 completes providers, portability, hardening and cutover. Each wave ends with a working MVP and a blocking gate; no wave starts before the previous gate is accepted.

### 2.3 Data flow, failure behavior and evolution

CLI/TUI/RPC input enters the Blood core. The core writes session events atomically, calls provider HTTP/TLS/SSE transports, runs built-in tools, and forwards extension-facing events to the compatibility host over local RPC. Extension tool calls and UI updates return through the same RPC channel. Provider or host failures are reported as structured errors; host crashes are contained and never write session files directly. The oracle judge compares normalized outputs and wire fixtures against the frozen reference; the bench gate compares measurements and fails on regressions.

Evolution path: after pi 1.12.0 parity and cutover, new pi releases are handled as a new frozen oracle revision and new dated TZ requirements; additional native providers or native extension APIs may be added only after the compatibility baseline is accepted. Deliberately not built now: a native JS engine, native npm resolver, native QuickJS-WASI replacement, or a new configuration format.

## 3. Functional requirements

- FR-01. Freeze reference pi 1.12.0, its Node runtime, model/provider fixtures and expected outputs as an immutable oracle; every compatibility claim is measured against it.
- FR-02. CLI compatibility: invocation flags, `-p`, `--mode json`, `--mode rpc`, session/model/thinking/tool flags, stdin/stdout/stderr separation, help/version output and exit codes match the reference.
- FR-03. RPC compatibility: JSONL commands, events, request ids, ordering, extension UI RPC, error objects and abort semantics match the reference protocol.
- FR-04. Session format compatibility: JSONL session files, headers, entries, branches, labels, migrations, resume/fork/tree, compaction entries and custom entries are read and written identically, and rollback to reference pi reads them without conversion.
- FR-05. Agent-loop parity: turn lifecycle, streaming deltas, reasoning/thinking, tool execution loop, steering/follow-up, abort, errors, retries, compaction triggers and usage/cost accounting match the reference.
- FR-06. Built-in tool parity: bash, read, edit, write, grep, find and ls outputs, truncation, image handling, exit codes, cwd, environment and timeout behavior match the reference.
- FR-07. Core provider transport parity: OpenAI Chat Completions, OpenAI Responses, Anthropic Messages and Gemini streaming SSE, tool calls, images, reasoning, usage, retries, custom base URLs and headers match recorded wire fixtures.
- FR-08. Extended provider parity: Bedrock, Azure, Vertex, model catalog/discovery, OAuth/subscriptions/service tiers, custom/virtual models, rate-limit and idle handling match the reference.
- FR-09. Settings and resources compatibility: settings.json, models.json, auth/credentials, skills, prompt templates, themes, AGENTS/project context, package manifests and resource discovery load unchanged from shared pi directories.
- FR-10. TUI parity: terminal input, differential rendering, editor, keybindings, autocomplete, slash commands, markdown/highlight/diff/tool/thinking rendering, layouts, overlays, sidebar, session picker, themes, fullscreen and clipboard match golden terminal frames.
- FR-11. Extension compatibility bridge: unmodified upstream TypeScript extensions using hooks/events, registerTool/Command/Provider, context/session/model/ui APIs and custom TUI components execute through the Node compatibility host over Blood RPC with identical observable behavior.
- FR-12. Package and resource compatibility: git/npm package installation and loading, settings packages, skills, prompt templates, themes and resource discovery work unchanged; pi-kit loads and runs without edits.
- FR-13. MCP and codemode compatibility: unmodified upstream MCP client and QuickJS-WASI codemode packages run through the compatibility host with identical tool exposure, lifecycle and errors.
- FR-14. Extension failure semantics: failing, crashing or timing-out extensions, missing packages and invalid configs yield reference-equivalent diagnostics and isolation without corrupting core state or session files.
- FR-15. Cross-platform compatibility: Linux, macOS and Windows clipboard, terminal, shell, path and process behavior match the reference where the reference supports the platform.
- FR-16. Migration and rollback: the launcher can switch between bloodpi and reference pi on shared config/session data; rollback is verified and requires no data rewrite.
- FR-17. Pure-Blood core mode: headless and interactive operation without active extensions, npm packages, MCP or codemode runs without spawning the Node host and meets the core performance budgets.
- FR-18. Compaction and long-session edge parity: context overflow, forced compaction, fork/replay, concurrent sessions, crash recovery, malformed/legacy files and large tool outputs/images preserve reference behavior and invariants.
- FR-19. Provider failure and auth edge parity: OAuth login/refresh/logout, 401/429/5xx, malformed SSE, disconnect, abort, idle timeout and retry behavior match reference behavior.
- FR-20. Golden oracle corpus and parity gates: CLI, RPC, sessions, tools, provider wire traffic, TUI frames, extensions, packages, MCP, codemode and negative cases are covered by runnable oracle fixtures; any diff blocks a gate.

## 4. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | Behavioral parity: 100% of the frozen golden corpus passes on Blood; no known compatibility diff survives a stage gate. |
| NFR-02 | Core purity: CLI, agent loop, sessions, tools, providers, config and TUI are implemented in Blood; Node is allowed only as the compatibility host for unmodified extensions, npm packages, MCP and codemode; the extension API contract is not forked. |
| NFR-03 | Performance on one host: core-only cold start <= 0.25x reference, RSS <= 0.5x, session load/parse <= 0.25x, TUI p95 frame <= 0.5x, agent-loop overhead <= 0.5x; extension-host mode <= 1.0x; no measured regression. |
| NFR-04 | Honest benchmarks: reference and candidate run the same corpus on the same host, median of 5, no fixture shortcuts; planted-slow mode exits 2; measured value, threshold and command are recorded. |
| NFR-05 | Data integrity: session/settings writes are atomic (temp+fsync+rename) where required, survive crash/kill -9/ENOSPC, and never leave partial or corrupt files. |
| NFR-06 | Security: no credentials or secrets in logs, telemetry, artifacts or error output; redaction matches reference; local host IPC is authenticated and not network-exposed. |
| NFR-07 | Host isolation: a Node-host crash, hang or timeout cannot corrupt Blood core state or session files; the core remains usable and reports the same diagnostic class as reference; host lifecycle and memory are bounded. |
| NFR-08 | Reproducible offline builds on Blood 0.0.26 with deterministic oracle/judge runs; two-tier builds (fast dev and release with optimization) and no network dependency in gates. |
| NFR-09 | Evidence discipline: every leaf unit has bad-path tests that fail before the fix, two consecutive clean passes from a clean state, an independent accepted review, a retrospective every two units and at stage boundaries, and a blocking stage exit gate. |
| NFR-10 | Freeze discipline: reference pi 1.12.0, oracle fixtures and pi-kit are read-only; no test, fixture or scenario is weakened to pass; changes stay inside bloodpi. |
| NFR-11 | Resource bounds: Node host spawns lazily only when needed, threads/file descriptors are bounded, shutdown is graceful and no orphan child processes remain. |
| NFR-12 | Contract discipline: CLI, RPC, session, tools, providers, extension bridge, TUI, performance and security contracts are written before implementation and updated when the oracle reveals a requirement. |

## 5. Constraints and fixed boundaries

- Reference platform: pi 1.12.0 on Node 22; Blood 0.0.26 toolchain; Linux primary host for gates, with macOS and Windows adapters required for parity features the reference supports.
- All compatibility artifacts live under `bloodpi`: TZ, TODO, task files, scenarios, contracts, oracle corpus, judge and bench harness. Reference pi and pi-kit are never edited.
- The Node compatibility host must run the unmodified upstream extension API contract. Any bridge behavior is additive transport only; it does not fork extension semantics.
- Shared pi directories and formats are never migrated in place. Switching launchers is the rollback mechanism.
- Gates are deterministic commands with exit codes; planted failures must produce exit 2. No gate depends on network access; provider wire traffic uses recorded fixtures, with optional live-provider checks kept outside gates.

## 6. Use cases and priority

| ID | Use case | Priority |
|---|---|---|
| UC-1 | Headless user runs `bloodpi -p` or JSON/RPC mode with built-in tools and sessions identical to reference. | 1 |
| UC-2 | Interactive user runs the full TUI with editor, sessions, themes and shortcuts identical to reference. | 1 |
| UC-3 | User loads unmodified pi-kit and upstream extensions, packages, MCP servers and codemode, and observes identical behavior. | 1 |
| UC-4 | User switches between reference pi and bloodpi on the same `~/.pi` data and rolls back safely. | 1 |
| UC-5 | Maintainer adds a new pi release or provider after parity without weakening the oracle or breaking formats. | 2 |

## 7. Delivery epics

- E0. Oracle, frozen contracts, golden corpus, parity judge, bench gate and workspace scaffold.
- E1. Headless Blood core: runtime primitives, HTTP/TLS/SSE PoC, sessions, config/resources, core providers, agent loop, built-in tools, CLI/RPC.
- E2. Interactive TUI parity: rendering, editor, conversation output, layout/themes, terminal/clipboard/session UI.
- E3. Extension compatibility: Node host bridge, full extension API, custom UI, packages/resources, MCP/codemode, extension corpus.
- E4. Full parity and cutover: extended providers/auth, long-session edges, cross-platform, full oracle/fuzz, performance hardening, migration and final cutover.

## 8. Acceptance

- Every requirement FR-01..FR-20 and NFR-01..NFR-12 maps to at least one leaf task and to bad-first Gherkin scenarios.
- Every stage exits with a working MVP and an end-to-end check: P0 oracle/judge/bench/scaffold; P1 headless core; P2 interactive TUI; P3 unmodified extensions/packages/MCP/codemode; P4 full parity, performance and cutover.
- The final audit compares the pinned card, TZ requirements, all scenarios, all four stage exits and the tree nodes against observed command output; discrepancies reopen work.
- Rollback verification switches from bloodpi to reference pi on shared `~/.pi` data with no format conversion and no data loss.

## 9. Work priority and delivery stages

- P0 is the core release result: full drop-in compatibility with pi 1.12.0 through a working headless core, TUI, extensions, full provider matrix, audit and verified rollback.
- P1 covers post-cutover improvements such as a newer pi release oracle or optional native extensions; P1 cannot replace any P0 compatibility gap.
- P2 covers optional optimizations or conveniences outside the frozen pi 1.12.0 release contract.
- Stages execute strictly in order P0 foundation -> headless -> TUI -> extensions -> cutover; each stage closes only after its gate task passes and all downstream dependencies remain closed until then.

## 10. Fixed contracts and parameters

| Contract | Scope |
|---|---|
| `docs/contracts/rdd-artifacts.md` | Workspace artifact, task, scenario, card and ledger formats |
| `docs/contracts/oracle.md` | Frozen reference install, fixture immutability, corpus layout and judge exit rules |
| `docs/contracts/cli.md` | CLI modes, flags, exit codes, streams, config and model resolution |
| `docs/contracts/rpc.md` | JSONL framing, commands, events, ids, abort and extension UI RPC |
| `docs/contracts/session-format.md` | Session JSONL entries, migrations, branches, labels, compaction, atomic writes |
| `docs/contracts/tools.md` | Built-in tool semantics, output truncation, images, exit codes, environment |
| `docs/contracts/providers.md` | Provider transport protocols, wire fixtures, auth, retries, usage and errors |
| `docs/contracts/extensions-bridge.md` | Node compatibility host boundary, local authenticated RPC, hooks/tools/commands/UI, failure isolation |
| `docs/contracts/tui.md` | Terminal protocol, differential render, editor, markdown, layouts, themes, clipboard and golden frames |
| `docs/contracts/perf.md` | Benchmark corpus, metrics, medians, thresholds, planted-slow exit 2 and evidence format |
| `docs/contracts/security.md` | Credential handling, redaction, local IPC authentication, host isolation and resource bounds |
