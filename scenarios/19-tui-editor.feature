Feature: Implement the prompt editor, keybindings, autocomplete and slash commands

  @P0 @bad
  Scenario: Cursor/edit/paste frame diverges
    Given multiline paste, history recall, cursor movement and deletion are scripted
    When the editor golden test runs
    Then it exits 2 and reports the mismatched editor frame or state
    And invariant: editor state transitions and rendered frames match reference

  @P0 @bad
  Scenario: Shortcut rejected during editor editing, history, multiline paste and cursor
    Given keybindings or completion are hardcoded to the test sequence only
    When the editor editing, history, multiline paste and cursor check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Completion or slash command diverges
    Given a slash command, ambiguous file mention or unknown keybinding is entered
    When the completion test runs
    Then it exits 2 and reports the mismatched completion list or command dispatch
    And invariant: autocomplete and command dispatch match reference without crashes

  @P0 @bad
  Scenario: Shortcut rejected during keybindings, autocomplete, slash and file mentions
    Given keybindings or completion are hardcoded to the test sequence only
    When the keybindings, autocomplete, slash and file mentions check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Editor editing and history frames match
    Given scripted key fixtures for editing/history/paste exist
    When Blood feeds keys and renders each step
    Then editor buffer, cursor and frames match the golden sequence

  @P0 @happy
  Scenario: Keybindings and autocomplete match
    Given keymap and project-file fixtures exist
    When Blood processes keys and completions
    Then selected completion, executed slash command and frame match the oracle

