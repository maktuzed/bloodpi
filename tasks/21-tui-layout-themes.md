---
id: "21"
title: "Implement layouts, sidebar/sessions, overlays, settings panels and themes"
priority: P0
status: pending
depends_on: ["G20"]
gate_out: G21
tz: ["§3 FR-10, FR-09; §4 NFR-01, NFR-02"]
scenarios: ["scenarios/21-tui-layout-themes.feature"]
contracts: ["docs/contracts/tui.md", "docs/contracts/cli.md"]
files: ["src/tui/layout.blood", "src/tui/sidebar.blood", "src/tui/overlays.blood", "src/tui/theme.blood", "tests/tui/layout/"]
---

# 21 — Implement layouts, sidebar/sessions, overlays, settings panels and themes

## Outcome

Sidebar/session list, layout resizing, overlays, settings/models panels and theme switching match reference terminal frames and state changes.

## Subtasks

### 21.1 Sidebar, session list and resize layout

- **Bad path -- Narrow resize overlaps or clips content.** Given the terminal is resized across narrow and wide breakpoints with a populated session list, when the layout golden check runs, then it exits 2 and names the first overlapping/clipped cell; invariant: layouts remain valid at every supported width and never corrupt state. `[TZ.md §3 FR-10, FR-09; §4 NFR-01, NFR-02]`
- **Bad path -- Shortcut rejected.** Given the layout is hardcoded to one terminal size, when the sidebar, session list and resize layout check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10, FR-09; §4 NFR-01, NFR-02]`
- **Happy path -- Layouts and sidebar match at all sizes.** Given golden layouts at multiple terminal sizes exist, when Blood renders the layout at each size, then all frames match golden cells and resize state is preserved. `[TZ.md §3 FR-10, FR-09; §4 NFR-01, NFR-02]`

### 21.2 Overlays, settings/models panels and themes

- **Bad path -- Overlay cancel leaves stale screen or wrong setting.** Given an overlay is opened, navigated, cancelled or confirms a setting/model change, when the overlay state check runs, then it exits 2 if the screen is stale or the persisted setting differs from reference; invariant: overlay transitions are reversible and settings changes match reference. `[TZ.md §3 FR-10, FR-09; §4 NFR-01, NFR-02]`
- **Bad path -- Shortcut rejected.** Given the layout is hardcoded to one terminal size, when the overlays, settings/models panels and themes check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10, FR-09; §4 NFR-01, NFR-02]`
- **Happy path -- Overlays, settings panels and themes match.** Given scripted panel interactions and setting fixtures exist, when Blood drives the panels and compares frames/state, then frame sequence, selected values and persisted changes match the oracle. `[TZ.md §3 FR-10, FR-09; §4 NFR-01, NFR-02]`

## Exit gate

Gate G21 opens when every scenario in `scenarios/21-tui-layout-themes.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
