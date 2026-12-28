# TODO — bloodpi

Basis: `TZ.md` §3 functional requirements, §4 non-functional requirements, §8 acceptance, §9 priority and stages.

Triage: epic — 40 leaf tasks in five stages, cross-system compatibility contract (Blood core + Node compatibility host) and two PoC risks.

40 leaf tasks in five stages; every task is a separate file in `tasks/`. A task starts only after every dependency gate is open and closes only with observed evidence.

## Scenario and task rules

- Every subtask has bad-path and happy-path scenarios; bad paths outnumber happy paths and come first.
- Every bad path names the error outcome and invariant; every task cites TZ requirement IDs, contracts and a scenario file.
- Every task follows the ten-step pipeline, two clean passes, independent accepted review, mandatory RETRO every two tasks and at stage boundaries.
- Status: `[ ]` pending, `[-]` active, `[x]` done, `[!]` blocked.

## Stage P0 — Foundation — oracle, contracts, golden corpus, judge, bench and scaffold (MVP-0, tasks 01–06)

- [x] 01 Freeze reference oracle pi 1.12.0 and testbed -- `tasks/01-freeze-oracle-testbed.md` -- no deps -> G01 -- `scenarios/01-freeze-oracle-testbed.feature`
  Bad paths: Missing reference binary; Oracle invocation leaks environment (`TZ.md FR-01, FR-20; NFR-10, NFR-12`).
- [x] 02 Freeze CLI, RPC, session, tools, provider, extension, TUI and performance contracts -- `tasks/02-freeze-contracts.md` -- G01 -> G02 -- `scenarios/02-freeze-contracts.feature`
  Bad paths: Missing reference command in contract; Unobserved behavior invented in contract (`TZ.md FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20; NFR-12, NFR-06, NFR-10`).
- [x] 03 Build the golden oracle corpus for headless, session, provider, TUI and extension behavior -- `tasks/03-golden-corpus.md` -- G02 -> G03 -- `scenarios/03-golden-corpus.feature`
  Bad paths: Fixture depends on live network; Non-deterministic golden frame (`TZ.md FR-01, FR-02, FR-03, FR-04, FR-06, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-18, FR-19, FR-20; NFR-01, NFR-04, NFR-06, NFR-10`).
- [x] 04 Implement the deterministic parity judge and planted-failure self-tests -- `tasks/04-parity-judge.md` -- G03 -> G04 -- `scenarios/04-parity-judge.feature`
  Bad paths: Semantic mismatch hidden by over-normalization; Planted corrupted fixture passes (`TZ.md FR-01, FR-20; NFR-01, NFR-03, NFR-04, NFR-09, NFR-10`).
- [x] 05 Implement the honest bench gate, baseline and planted-slow failure -- `tasks/05-bench-gate.md` -- G04 -> G05 -- `scenarios/05-bench-gate.feature`
  Bad paths: Reference and candidate run different workloads; Planted slow candidate exits 0 (`TZ.md FR-17, FR-20; NFR-03, NFR-04, NFR-08, NFR-09`).
- [x] 06 Create the Blood workspace scaffold, offline build system and WAVE-EXIT P0 -- `tasks/06-workspace-build-p0-exit.md` -- G05 -> G06 -- `scenarios/06-workspace-build-p0-exit.feature`
  Bad paths: Build needs network or writes outside workspace; Gate passes on a partial corpus (`TZ.md FR-01, FR-17, FR-20; NFR-02, NFR-08, NFR-09, NFR-10, NFR-12`).

## Stage P1 — Headless Blood core — HTTP/TLS/SSE PoC, sessions, config, providers, loop, tools, CLI/RPC (MVP-1, tasks 07–17)

- [x] 07 Implement Blood runtime primitives: JSON, filesystem, process and redacted logging -- `tasks/07-runtime-primitives.md` -- G06 -> G07 -- `scenarios/07-runtime-primitives.feature`
  Bad paths: Malformed JSON accepted or crashes; Subprocess secrets leak into logs (`TZ.md FR-17; NFR-02, NFR-06, NFR-08`).
- [ ] 08 PoC: Blood HTTP/TLS/SSE streaming to a mock OpenAI-compatible provider -- `tasks/08-poc-http-tls-sse.md` -- G07 -> G08 -- `scenarios/08-poc-http-tls-sse.feature`
  Bad paths: Truncated TLS or SSE frame accepted; Abort or disconnect leaks a process or hangs (`TZ.md FR-07, FR-17; NFR-02, NFR-03, NFR-04, NFR-08`).
- [ ] 09 Implement the session model, JSONL parser/writer, migrations and branch tree -- `tasks/09-session-store.md` -- G08 -> G09 -- `scenarios/09-session-store.feature`
  Bad paths: Partial write on crash or ENOSPC; Malformed or legacy session is dropped silently (`TZ.md FR-04, FR-18; NFR-05, NFR-01, NFR-10`).
- [ ] 10 Implement settings, models, credentials, skills, prompts, themes and context loading -- `tasks/10-config-resources.md` -- G09 -> G10 -- `scenarios/10-config-resources.feature`
  Bad paths: Invalid config or credential leaks secret; Broken resource path crashes or is skipped silently (`TZ.md FR-09, FR-12; NFR-02, NFR-06, NFR-01`).
- [ ] 11 Implement OpenAI Chat Completions and Responses provider transports -- `tasks/11-providers-openai.md` -- G10 -> G11 -- `scenarios/11-providers-openai.feature`
  Bad paths: Malformed SSE or API error maps wrong; Responses reasoning or usage is lost (`TZ.md FR-07, FR-19; NFR-01, NFR-02, NFR-06`).
- [ ] 12 Implement Anthropic Messages and Gemini provider transports -- `tasks/12-providers-anthropic-gemini.md` -- G11 -> G12 -- `scenarios/12-providers-anthropic-gemini.feature`
  Bad paths: Anthropic stream/tool/image mismatch; Gemini function call or usage mismatch (`TZ.md FR-07, FR-19; NFR-01, NFR-02, NFR-06`).
- [ ] 13 Implement the agent loop: turns, tool execution, steering, abort, retries and compaction triggers -- `tasks/13-agent-loop.md` -- G12 -> G13 -- `scenarios/13-agent-loop.feature`
  Bad paths: Tool error corrupts or hangs the turn; Abort during stream leaves dangling tool call (`TZ.md FR-05, FR-18; NFR-01, NFR-02, NFR-05`).
- [ ] 14 Implement built-in tools bash, read, edit, write, grep, find and ls -- `tasks/14-builtin-tools.md` -- G13 -> G14 -- `scenarios/14-builtin-tools.feature`
  Bad paths: Truncation or image read differs from reference; Failed edit/write mutates the target (`TZ.md FR-06, FR-17; NFR-01, NFR-02, NFR-05, NFR-06`).
- [ ] 15 Implement the CLI, headless modes and JSONL RPC server -- `tasks/15-cli-rpc.md` -- G14 -> G15 -- `scenarios/15-cli-rpc.feature`
  Bad paths: Unknown flag or conflicting mode still creates a session; Out-of-order or uncorrelated RPC events (`TZ.md FR-02, FR-03, FR-05; NFR-01, NFR-02, NFR-06`).
- [ ] 16 Run the core parity corpus, benchmark core mode and hold RETRO-1 -- `tasks/16-core-parity-retro1.md` -- G15 -> G16 -- `scenarios/16-core-parity-retro1.feature`
  Bad paths: Skipped fixture or missed core threshold passes; Open retrospective finding remains (`TZ.md FR-17, FR-20; NFR-01, NFR-02, NFR-03, NFR-04, NFR-09`).
- [ ] 17 WAVE-EXIT P1: prove headless MVP-1 end to end -- `tasks/17-wave-exit-mvp1.md` -- G16 -> G17 -- `scenarios/17-wave-exit-mvp1.feature`
  Bad paths: Any headless fixture fails or Node host is spawned; Missing evidence or corrupted rollback data (`TZ.md FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-17, FR-20; NFR-01, NFR-02, NFR-03, NFR-09`).

## Stage P2 — TUI interactive parity (MVP-2, tasks 18–24)

- [ ] 18 Implement TUI primitives: screen buffer, raw input, differential renderer and resize -- `tasks/18-tui-primitives.md` -- G17 -> G18 -- `scenarios/18-tui-primitives.feature`
  Bad paths: Unknown escape or EOF leaves terminal raw; Wide character or resize frame mismatch (`TZ.md FR-10, FR-17; NFR-01, NFR-02, NFR-03`).
- [ ] 19 Implement the prompt editor, keybindings, autocomplete and slash commands -- `tasks/19-tui-editor.md` -- G18 -> G19 -- `scenarios/19-tui-editor.feature`
  Bad paths: Cursor/edit/paste frame diverges; Completion or slash command diverges (`TZ.md FR-10; NFR-01, NFR-02`).
- [ ] 20 Implement conversation rendering: markdown, highlight, diff, tool output and thinking -- `tasks/20-tui-conversation.md` -- G19 -> G20 -- `scenarios/20-tui-conversation.feature`
  Bad paths: Malformed markdown or ANSI mismatch; Large tool output or diff renders incorrectly (`TZ.md FR-10; NFR-01, NFR-02, NFR-03`).
- [ ] 21 Implement layouts, sidebar/sessions, overlays, settings panels and themes -- `tasks/21-tui-layout-themes.md` -- G20 -> G21 -- `scenarios/21-tui-layout-themes.feature`
  Bad paths: Narrow resize overlaps or clips content; Overlay cancel leaves stale screen or wrong setting (`TZ.md FR-10, FR-09; NFR-01, NFR-02`).
- [ ] 22 Implement fullscreen/terminal modes, clipboard and session picker UI -- `tasks/22-tui-terminal-sessions.md` -- G21 -> G22 -- `scenarios/22-tui-terminal-sessions.feature`
  Bad paths: Exit or crash leaves alt-screen or raw mode; Clipboard failure or missing session corrupts UI/session (`TZ.md FR-10, FR-15, FR-16; NFR-01, NFR-02`).
- [ ] 23 Run TUI golden/scripted parity, frame timing benchmark and RETRO-2 -- `tasks/23-tui-parity-retro2.md` -- G22 -> G23 -- `scenarios/23-tui-parity-retro2.feature`
  Bad paths: Any frame diff or skipped scripted scenario; p95 frame over budget or retrospective finding open (`TZ.md FR-10, FR-20; NFR-01, NFR-03, NFR-04, NFR-09`).
- [ ] 24 WAVE-EXIT P2: prove interactive TUI MVP-2 end to end -- `tasks/24-wave-exit-mvp2.md` -- G23 -> G24 -- `scenarios/24-wave-exit-mvp2.feature`
  Bad paths: Interactive flow fails or pure mode spawns Node; Missing stage evidence or unrestored terminal (`TZ.md FR-10, FR-17, FR-20; NFR-01, NFR-02, NFR-03, NFR-09`).

## Stage P3 — Extensions, packages, MCP and codemode (MVP-3, tasks 25–32)

- [ ] 25 PoC: load an unmodified TypeScript extension via the Node compatibility host over authenticated Blood RPC -- `tasks/25-poc-extension-host.md` -- G24 -> G25 -- `scenarios/25-poc-extension-host.feature`
  Bad paths: Unauthenticated connection accepted or orphan host remains; Extension needs edits or hook effect missing (`TZ.md FR-11, FR-14; NFR-02, NFR-06, NFR-07, NFR-11`).
- [ ] 26 Implement the full extension API bridge: events, hooks, tools, commands, providers and ctx -- `tasks/26-extension-api-bridge.md` -- G25 -> G26 -- `scenarios/26-extension-api-bridge.feature`
  Bad paths: Hook ordering or registration mismatch; Context call mutates wrong session or hangs (`TZ.md FR-11, FR-14; NFR-01, NFR-02, NFR-07, NFR-11`).
- [ ] 27 Implement custom extension UI rendering and extension UI RPC -- `tasks/27-extension-ui-bridge.md` -- G26 -> G27 -- `scenarios/27-extension-ui-bridge.feature`
  Bad paths: Component frame or input diverges; UI RPC order, cancel or modal cleanup mismatch (`TZ.md FR-11, FR-10, FR-03; NFR-01, NFR-02, NFR-07`).
- [ ] 28 Implement packages and resources: git/npm install, settings packages, skills, prompts, themes and AGENTS -- `tasks/28-packages-resources.md` -- G27 -> G28 -- `scenarios/28-packages-resources.feature`
  Bad paths: Offline package fixture leaves partial state or wrong error; Broken resource crashes or edits user files (`TZ.md FR-12, FR-09; NFR-01, NFR-02, NFR-05, NFR-06`).
- [ ] 29 Implement MCP and codemode compatibility through unmodified upstream packages -- `tasks/29-mcp-codemode.md` -- G28 -> G29 -- `scenarios/29-mcp-codemode.feature`
  Bad paths: MCP server failure or hang leaks child or hangs core; Codemode timeout or syntax error mishandled (`TZ.md FR-13, FR-14; NFR-01, NFR-02, NFR-07, NFR-11`).
- [ ] 30 Run the extension corpus: pi-kit, upstream examples, synthetic API matrix and failures -- `tasks/30-extension-corpus.md` -- G29 -> G30 -- `scenarios/30-extension-corpus.feature`
  Bad paths: Any extension needs edits or shows a behavior diff; Host crash corrupts session or diagnostic differs (`TZ.md FR-14, FR-11, FR-12, FR-13; NFR-01, NFR-02, NFR-07, NFR-10`).
- [ ] 31 Run full extension integration parity, extension-mode bench and RETRO-3 -- `tasks/31-extension-parity-retro3.md` -- G30 -> G31 -- `scenarios/31-extension-parity-retro3.feature`
  Bad paths: Any extension fixture diff, leak or unwanted host spawn; Extension regression over budget or open retro finding (`TZ.md FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; NFR-01, NFR-03, NFR-04, NFR-07, NFR-09`).
- [ ] 32 WAVE-EXIT P3: prove drop-in MVP-3 with unmodified pi-kit, MCP and codemode -- `tasks/32-wave-exit-mvp3.md` -- G31 -> G32 -- `scenarios/32-wave-exit-mvp3.feature`
  Bad paths: Any session/command/tool/UI diff or extension edit needed; Missing evidence or broken rollback (`TZ.md FR-11, FR-12, FR-13, FR-14, FR-17, FR-20; NFR-01, NFR-02, NFR-03, NFR-07, NFR-09`).

## Stage P4 — Full parity, performance and cutover (Final cutover, tasks 33–40)

- [ ] 33 Implement extended providers: Bedrock, Azure, Vertex and model catalog/discovery -- `tasks/33-providers-extended.md` -- G32 -> G33 -- `scenarios/33-providers-extended.feature`
  Bad paths: Cloud auth/endpoint/stream mismatch; Missing or stale catalog yields wrong fallback (`TZ.md FR-08, FR-09; NFR-01, NFR-02, NFR-06`).
- [ ] 34 Implement OAuth, subscriptions and provider failure/retry/idle edge parity -- `tasks/34-auth-retry-edges.md` -- G33 -> G34 -- `scenarios/34-auth-retry-edges.feature`
  Bad paths: Token leak or wrong refresh corrupts state; Wrong retry or duplicate request leaves half session (`TZ.md FR-08, FR-19; NFR-01, NFR-06, NFR-09`).
- [ ] 35 Harden compaction and long-session edge cases -- `tasks/35-session-edges.md` -- G34 -> G35 -- `scenarios/35-session-edges.feature`
  Bad paths: Compaction loses tool result or duplicates messages; Concurrent/crash/ENOSPC corrupts or loses session (`TZ.md FR-18, FR-04, FR-05; NFR-05, NFR-01, NFR-04`).
- [ ] 36 Implement Linux, macOS and Windows platform adapters -- `tasks/36-platform-adapters.md` -- G35 -> G36 -- `scenarios/36-platform-adapters.feature`
  Bad paths: Platform command error or path mismatch; Kill/shutdown leaves orphan or wrong exit (`TZ.md FR-15, FR-10, FR-06; NFR-01, NFR-02`).
- [ ] 37 Run the full oracle corpus, fuzz and negative/long-run suite -- `tasks/37-full-oracle-fuzz.md` -- G36 -> G37 -- `scenarios/37-full-oracle-fuzz.feature`
  Bad paths: Any skip/fail or crash on malformed input; FD/thread/memory leak or orphan process (`TZ.md FR-20, FR-18, FR-19; NFR-01, NFR-04, NFR-07, NFR-09`).
- [ ] 38 Performance hardening: profiling, PGO/LTO release build and strict bench gate -- `tasks/38-perf-hardening.md` -- G37 -> G38 -- `scenarios/38-perf-hardening.feature`
  Bad paths: Any core metric misses threshold or regresses; Build non-reproducible or planted-slow passes (`TZ.md FR-17, FR-20; NFR-03, NFR-04, NFR-08, NFR-09`).
- [ ] 39 Implement migration, rollback, launcher, documentation sync and real pi-kit session check -- `tasks/39-migration-rollback.md` -- G38 -> G39 -- `scenarios/39-migration-rollback.feature`
  Bad paths: Rollback requires migration or loses data; Docs/contracts stale or secret leak in artifacts (`TZ.md FR-16, FR-04, FR-09; NFR-05, NFR-06, NFR-10, NFR-12`).
- [ ] 40 WAVE-EXIT P4: final audit, acceptance and cutover -- `tasks/40-wave-exit-final-cutover.md` -- G39 -> G40 -- `scenarios/40-wave-exit-final-cutover.feature`
  Bad paths: Uncovered requirement or failing gate blocks acceptance; Cutover unverified or rollback incomplete (`TZ.md FR-01..FR-20; NFR-01..NFR-12`).

## Gates and parallelism

- Stage exits: G06 (P0/MVP-0), G17 (P1/MVP-1), G24 (P2/MVP-2), G32 (P3/MVP-3), G40 (final cutover); every gate is blocking.
- Tasks are ordered by gates in the current plan; parallel work starts only when files are disjoint and all dependency gates are open.
- RETRO checkpoints are embedded at tasks 16, 23, 31 and 40; a stage exit never closes with an open finding.
