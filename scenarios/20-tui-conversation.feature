Feature: Implement conversation rendering: markdown, highlight, diff, tool output and thinking

  @P0 @bad
  Scenario: Malformed markdown or ANSI mismatch
    Given markdown with nested code, Unicode, malformed fences and a theme is rendered
    When the conversation golden diff runs
    Then it exits 2 and reports the first mismatched cell or ANSI attribute
    And invariant: malformed markdown and theme rendering never crash and match reference frames

  @P0 @bad
  Scenario: Shortcut rejected during markdown, code highlighting and theme colors
    Given rendering fixtures return precomputed literal frames
    When the markdown, code highlighting and theme colors check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Large tool output or diff renders incorrectly
    Given a truncated large tool output, diff hunk, thinking block and usage meter are rendered
    When the rendering check runs
    Then it exits 2 on truncation, overflow, missing styling or incorrect status fields
    And invariant: large outputs and status blocks preserve reference layout and truncation

  @P0 @bad
  Scenario: Shortcut rejected during diff, tool output, thinking and status rendering
    Given rendering fixtures return precomputed literal frames
    When the diff, tool output, thinking and status rendering check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Markdown and highlighting frames match
    Given markdown fixtures at fixed width and theme exist
    When Blood renders the messages to a frame
    Then cell/ANSI output matches the golden frame

  @P0 @happy
  Scenario: Diff, tool, thinking and status frames match
    Given fixtures for diffs, large tool results, thinking and usage exist
    When Blood renders each block
    Then frames and truncation markers match the oracle

