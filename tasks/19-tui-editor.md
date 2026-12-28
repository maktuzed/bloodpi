---
id: "19"
title: "Implement the prompt editor, keybindings, autocomplete and slash commands"
priority: P0
status: pending
depends_on: ["G18"]
gate_out: G19
tz: ["§3 FR-10; §4 NFR-01, NFR-02"]
scenarios: ["scenarios/19-tui-editor.feature"]
contracts: ["docs/contracts/tui.md", "docs/contracts/cli.md"]
files: ["src/tui/editor.blood", "src/tui/keybindings.blood", "src/tui/autocomplete.blood", "tests/tui/editor/"]
---

# 19 — Implement the prompt editor, keybindings, autocomplete and slash commands

## Outcome

The Blood prompt editor matches reference line editing, history, paste, keybindings, autocomplete, slash commands and file mentions.

## Subtasks

### 19.1 Editor editing, history, multiline paste and cursor

- **Bad path -- Cursor/edit/paste frame diverges.** Given multiline paste, history recall, cursor movement and deletion are scripted, when the editor golden test runs, then it exits 2 and reports the mismatched editor frame or state; invariant: editor state transitions and rendered frames match reference. `[TZ.md §3 FR-10; §4 NFR-01, NFR-02]`
- **Bad path -- Shortcut rejected.** Given keybindings or completion are hardcoded to the test sequence only, when the editor editing, history, multiline paste and cursor check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10; §4 NFR-01, NFR-02]`
- **Happy path -- Editor editing and history frames match.** Given scripted key fixtures for editing/history/paste exist, when Blood feeds keys and renders each step, then editor buffer, cursor and frames match the golden sequence. `[TZ.md §3 FR-10; §4 NFR-01, NFR-02]`

### 19.2 Keybindings, autocomplete, slash and file mentions

- **Bad path -- Completion or slash command diverges.** Given a slash command, ambiguous file mention or unknown keybinding is entered, when the completion test runs, then it exits 2 and reports the mismatched completion list or command dispatch; invariant: autocomplete and command dispatch match reference without crashes. `[TZ.md §3 FR-10; §4 NFR-01, NFR-02]`
- **Bad path -- Shortcut rejected.** Given keybindings or completion are hardcoded to the test sequence only, when the keybindings, autocomplete, slash and file mentions check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-10; §4 NFR-01, NFR-02]`
- **Happy path -- Keybindings and autocomplete match.** Given keymap and project-file fixtures exist, when Blood processes keys and completions, then selected completion, executed slash command and frame match the oracle. `[TZ.md §3 FR-10; §4 NFR-01, NFR-02]`

## Exit gate

Gate G19 opens when every scenario in `scenarios/19-tui-editor.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
