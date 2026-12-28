---
id: "10"
title: "Implement settings, models, credentials, skills, prompts, themes and context loading"
priority: P0
status: done
depends_on: ["G09"]
gate_out: G10
tz: ["§3 FR-09, FR-12; §4 NFR-02, NFR-06, NFR-01"]
scenarios: ["scenarios/10-config-resources.feature"]
contracts: ["docs/contracts/cli.md", "docs/contracts/providers.md", "docs/contracts/security.md"]
files: ["src/core/config.blood", "src/core/models.blood", "src/core/credentials.blood", "src/core/resources.blood", "tests/config/"]
---

# 10 — Implement settings, models, credentials, skills, prompts, themes and context loading

## Outcome

Blood resolves settings, models, credential sources, skills, prompt templates, themes and project context from the shared pi directories with reference-compatible precedence and errors.

## Subtasks

### 10.1 Settings, models and credentials resolution parity

- **Bad path -- Invalid config or credential leaks secret.** Given settings/models contain invalid JSON or a canary secret appears in an error, when the config parity check runs, then it exits 2 with the reference error class and redacts the canary; invariant: config errors are safe and match reference precedence. `[TZ.md §3 FR-09, FR-12; §4 NFR-02, NFR-06, NFR-01]`
- **Bad path -- Shortcut rejected.** Given default model lists or resource paths are hardcoded instead of loaded from the shared pi layout, when the settings, models and credentials resolution parity check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-09, FR-12; §4 NFR-02, NFR-06, NFR-01]`
- **Happy path -- Settings, models and credentials resolve like reference.** Given layered global/project/env fixtures with known precedence exist, when Blood resolves effective settings, models and credentials, then the resolved view and diagnostics match the oracle. `[TZ.md §3 FR-09, FR-12; §4 NFR-02, NFR-06, NFR-01]`

### 10.2 Skills, prompt templates, themes and project context discovery

- **Bad path -- Broken resource path crashes or is skipped silently.** Given a missing or unreadable resource directory or file exists, when the resources check runs, then it exits 2 and returns the reference diagnostic; invariant: resource discovery is deterministic and never mutates user files. `[TZ.md §3 FR-09, FR-12; §4 NFR-02, NFR-06, NFR-01]`
- **Bad path -- Shortcut rejected.** Given default model lists or resource paths are hardcoded instead of loaded from the shared pi layout, when the skills, prompt templates, themes and project context discovery check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-09, FR-12; §4 NFR-02, NFR-06, NFR-01]`
- **Happy path -- Resources and context discovered unchanged.** Given shared pi skill/prompt/theme/AGENTS fixtures exist, when Blood discovers resources for the fixture project, then the discovered list, precedence and rendered context match the oracle. `[TZ.md §3 FR-09, FR-12; §4 NFR-02, NFR-06, NFR-01]`

## Exit gate

Gate G10 opens when every scenario in `scenarios/10-config-resources.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

- `rm -rf .blood build && scripts/ci.sh && rm -rf .blood build && scripts/ci.sh && python3 scripts/todo.py validate` | P0 WAVE-EXIT PASS twice on clean states: 18 checks passed (build-dev, build-release, blood-check, blood-lint, blood-test, mvp0-demo, oracle-verify, oracle-selftest, corpus-verify, judge-selftest, judge-reference, bench-validate, bench-selftest, contracts-check, contracts-review, contracts-tests, parity-tests, todo-validate); blood-check ok; blood-lint 0 findings; blood-test 56/56 passed (core config 8 plus session/jsonl/http/sse/tls/json/fs/process/log/util and POC tests); deterministic report build/p0/ci-report.json sha256 37640a7d6380a38d81ae8d335455cf47701f61326238441371edbcaf7d9d0e4d identical on both clean passes; config tests match reference goldens settings_effective.json, settings_untrusted.json, invalid_diagnostics.json, models_expected.json, credentials_expected.json and resources_expected.json including project trust layering, legacy migration, safe canary-free invalid JSON diagnostics with line and column, models overrides and scoped resolution, credential precedence from runtime over stored auth over models.json raw/env/command over env API keys with hashed keys and templated headers, deterministic AGENTS.override/AGENTS/CLAUDE precedence, skills, prompt argument expansion, themes and system prompt sections; python3 tests/config/check_config_gate.py prints config gate OK and --selftest prints config gate selftest OK proving exit 2 forbidden shortcut for edited golden, extra golden, fixture or oracle file, hardcoded fixture tokens, missing .pi config dir or noncanonical JSON; planted mutations covering project trust ignored, legacy migration skipped, invalid JSON message and error class wrong, model override ignored, context window defaulted, runtime credential precedence dropped, command resolution skipped, provider env map wrong, header template unresolved, AGENTS override priority wrong, quoted prompt args unparsed, missing skill diagnostic wrong and ARGUMENTS marker broken fail targeted config tests and gate tamper mutations exit 2 forbidden shortcut; todo.py validate OK | Linux Nix Blood 0.0.25 offline toolchain; settings/models/credentials/resources modules are library-level and not yet wired into CLI/RPC (tasks 11-15); reference goldens and fixtures are untouched and protected by tests/config/golden/MANIFEST.sha256 and tests/config/fixtures/MANIFEST.sha256 with oracle corpus hashes verified; no live network used; 374 needless clone advice findings removed to reach blood-lint 0 findings

