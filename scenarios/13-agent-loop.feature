Feature: Implement the agent loop: turns, tool execution, steering, abort, retries and compaction triggers

  @P0 @bad
  Scenario: Tool error corrupts or hangs the turn
    Given a mocked provider returns a tool call whose tool fails, times out or returns an error
    When the agent-loop fixture check runs
    Then it exits 2 and compares the terminal error and message sequence with the golden session
    And invariant: every turn has a complete ordered event/message sequence and no dangling tool call

  @P0 @bad
  Scenario: Shortcut rejected during turn lifecycle and tool execution loop
    Given the loop bypasses provider/session state through a mock shortcut
    When the turn lifecycle and tool execution loop check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Abort during stream leaves dangling tool call
    Given an abort or retry is triggered while streaming or between tool calls
    When the loop edge check runs
    Then it exits 2 on dangling calls, duplicate requests or missing terminal state
    And invariant: abort and retry always terminate cleanly and record reference-identical state

  @P0 @bad
  Scenario: Shortcut rejected during steering, follow-up, abort, retry and compaction trigger
    Given the loop bypasses provider/session state through a mock shortcut
    When the steering, follow-up, abort, retry and compaction trigger check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Turn and tool loop match reference events
    Given a recorded multi-step tool loop fixture is available
    When Blood runs the loop against the mock provider and tool
    Then event order, tool results and session entries match the oracle

  @P0 @happy
  Scenario: Steering, abort, retry and compaction triggers match
    Given fixtures cover steer/follow-up, abort timing, retry and context overflow
    When Blood executes each edge fixture
    Then events, usage and compaction trigger points match the golden output

