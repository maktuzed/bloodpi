---
id: "10"
title: "Implement settings, models, credentials, skills, prompts, themes and context loading"
priority: P0
status: pending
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

Pending (task not started).
