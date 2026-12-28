Feature: Implement fullscreen/terminal modes, clipboard and session picker UI

  @P0 @bad
  Scenario: Exit or crash leaves alt-screen or raw mode
    Given the UI exits, crashes or receives SIGTERM in fullscreen mode
    When the terminal state test runs
    Then it exits 2 if alt-screen/raw mode is not restored or the escape sequence differs
    And invariant: terminal state is restored on every exit path

  @P0 @bad
  Scenario: Shortcut rejected during fullscreen, non-fullscreen and terminal restore
    Given platform clipboard or paths are mocked only for Linux tests while claiming cross-platform parity
    When the fullscreen, non-fullscreen and terminal restore check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Clipboard failure or missing session corrupts UI/session
    Given clipboard is unavailable or the session picker selects a missing/legacy session
    When the session UI check runs
    Then it exits 2 if the diagnostic differs, the UI crashes or session files are mutated
    And invariant: clipboard errors degrade safely and session selection never corrupts data

  @P0 @bad
  Scenario: Shortcut rejected during clipboard and session picker resume/fork ui
    Given platform clipboard or paths are mocked only for Linux tests while claiming cross-platform parity
    When the clipboard and session picker resume/fork ui check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Fullscreen and terminal restore match reference
    Given a pseudo-terminal records enter/exit and crash sequences
    When Blood enters and exits both modes
    Then escape sequences and final terminal state match the oracle

  @P0 @happy
  Scenario: Clipboard and session picker actions match
    Given pseudo-terminal and session fixtures are available
    When Blood drives picker/resume/fork and clipboard actions
    Then frames, resulting session state and diagnostics match reference

