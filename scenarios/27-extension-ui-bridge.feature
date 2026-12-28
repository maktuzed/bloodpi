Feature: Implement custom extension UI rendering and extension UI RPC

  @P0 @bad
  Scenario: Component frame or input diverges
    Given an unmodified extension renders a custom component and receives key/selection input
    When the extension UI golden test runs
    Then it exits 2 on frame diff or missing input delivery
    And invariant: extension UI components match reference frames and input semantics

  @P0 @bad
  Scenario: Shortcut rejected during custom tui component rendering and input
    Given TUI directly renders a static placeholder instead of the host component
    When the custom tui component rendering and input check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: UI RPC order, cancel or modal cleanup mismatch
    Given extension UI RPC requests, responses, cancellations and modal close events are scripted
    When the UI RPC transcript check runs
    Then it exits 2 on ordering, correlation, cancellation or leaked modal state
    And invariant: UI RPC matches reference protocol and cleans up modal state

  @P0 @bad
  Scenario: Shortcut rejected during extension ui rpc commands/events and modal lifecycle
    Given TUI directly renders a static placeholder instead of the host component
    When the extension ui rpc commands/events and modal lifecycle check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Custom extension UI frames and input match
    Given an unmodified upstream/example UI extension and scripted keys exist
    When Blood renders through the host bridge and compares frames
    Then every golden frame and resulting extension state matches the oracle

  @P0 @happy
  Scenario: Extension UI RPC transcripts match
    Given recorded UI RPC transcripts and a mock extension exist
    When the bridge and core replay the dialog lifecycle
    Then events, ids, cancellations and final UI state match the oracle

