Feature: Implement TUI primitives: screen buffer, raw input, differential renderer and resize

  @P0 @bad
  Scenario: Unknown escape or EOF leaves terminal raw
    Given an unknown escape sequence, EOF or resize arrives during a session
    When the terminal primitive test runs
    Then it exits 2 if terminal state is not restored or input parsing diverges from the reference
    And invariant: terminal modes are always restored and input events match the contract

  @P0 @bad
  Scenario: Shortcut rejected during terminal raw mode, input parsing and resize
    Given the renderer prints a canned frame ignoring input
    When the terminal raw mode, input parsing and resize check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Wide character or resize frame mismatch
    Given CJK/emoji, combining marks and mid-run resize occur in the frame stream
    When the golden frame comparison runs
    Then it exits 2 and reports the first differing cell
    And invariant: differential rendering produces reference-identical cells with no stale cells

  @P0 @bad
  Scenario: Shortcut rejected during differential screen renderer and unicode widths
    Given the renderer prints a canned frame ignoring input
    When the differential screen renderer and unicode widths check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Raw input and resize events match reference
    Given a pseudo-terminal fixture emits key sequences, escape codes and resizes
    When Blood parses events and restores terminal state
    Then parsed events and terminal restore sequence match golden expectations

  @P0 @happy
  Scenario: Differential renderer matches reference frames
    Given fixed-size pseudo-terminal and golden cell snapshots exist
    When Blood renders updates and compares normalized frames
    Then frames match golden snapshots and resize updates redraw completely

