---
id: "28"
title: "Implement packages and resources: git/npm install, settings packages, skills, prompts, themes and AGENTS"
priority: P0
status: pending
depends_on: ["G27"]
gate_out: G28
tz: ["§3 FR-12, FR-09; §4 NFR-01, NFR-02, NFR-05, NFR-06"]
scenarios: ["scenarios/28-packages-resources.feature"]
contracts: ["docs/contracts/extensions-bridge.md", "docs/contracts/cli.md", "docs/contracts/security.md"]
files: ["src/core/packages.blood", "host/package_loader.blood", "tests/packages/"]
---

# 28 — Implement packages and resources: git/npm install, settings packages, skills, prompts, themes and AGENTS

## Outcome

Package installation/loading from settings and git/npm fixtures, resource discovery, skills, prompt templates, themes and project context work unchanged against the shared pi layout.

## Subtasks

### 28.1 Package install/load and settings packages

- **Bad path -- Offline package fixture leaves partial state or wrong error.** Given a local git/npm package fixture is missing a dependency, fails install or loads from settings, when the package check runs, then it exits 2 on partial config state, modified user files or wrong error; invariant: failed package operations leave config and package directories unchanged. `[TZ.md §3 FR-12, FR-09; §4 NFR-01, NFR-02, NFR-05, NFR-06]`
- **Bad path -- Shortcut rejected.** Given packages are manually copied or whitelisted instead of going through the package pipeline, when the package install/load and settings packages check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-12, FR-09; §4 NFR-01, NFR-02, NFR-05, NFR-06]`
- **Happy path -- Packages install and load from fixtures.** Given offline git/npm package fixtures and settings package manifests exist, when Blood installs/loads packages and compares resource lists, then package state, loaded resources and diagnostics match the oracle. `[TZ.md §3 FR-12, FR-09; §4 NFR-01, NFR-02, NFR-05, NFR-06]`

### 28.2 Resources discovery, skills, prompts, themes and AGENTS context

- **Bad path -- Broken resource crashes or edits user files.** Given a broken skill/prompt/theme/AGENTS file or missing directory is encountered, when the resources parity check runs, then it exits 2 on crash, silent skip, wrong precedence or user-file mutation; invariant: discovery is read-only and matches reference precedence/errors. `[TZ.md §3 FR-12, FR-09; §4 NFR-01, NFR-02, NFR-05, NFR-06]`
- **Bad path -- Shortcut rejected.** Given packages are manually copied or whitelisted instead of going through the package pipeline, when the resources discovery, skills, prompts, themes and agents context check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-12, FR-09; §4 NFR-01, NFR-02, NFR-05, NFR-06]`
- **Happy path -- Resources, skills, prompts, themes and context match.** Given shared pi resource fixtures with valid and broken files exist, when Blood discovers and renders resources, then discovered lists, rendered context and diagnostics match the oracle. `[TZ.md §3 FR-12, FR-09; §4 NFR-01, NFR-02, NFR-05, NFR-06]`

## Exit gate

Gate G28 opens when every scenario in `scenarios/28-packages-resources.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
