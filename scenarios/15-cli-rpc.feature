Feature: Implement the CLI, headless modes and JSONL RPC server

  @P0 @bad
  Scenario: Unknown flag or conflicting mode still creates a session
    Given invalid flags, missing values or conflicting modes are passed
    When the CLI parity check runs
    Then the process exits 2 with the reference diagnostic and creates no session file
    And invariant: invalid CLI input never mutates session or config state

  @P0 @bad
  Scenario: Shortcut rejected during cli flags, streams and exit codes
    Given the RPC mock server returns fixed events regardless of commands
    When the cli flags, streams and exit codes check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Out-of-order or uncorrelated RPC events
    Given a command stream mixes prompt, abort and session queries with invalid payloads
    When the RPC transcript check runs
    Then it exits 2 on uncorrelated ids, order violations, crashes or missing terminal events
    And invariant: RPC stream is ordered, correlated and every command reaches a terminal state

  @P0 @bad
  Scenario: Shortcut rejected during rpc commands, events, ids, abort and errors
    Given the RPC mock server returns fixed events regardless of commands
    When the rpc commands, events, ids, abort and errors check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: CLI headless fixtures match reference
    Given recorded CLI fixtures with flags, stdin, stdout/stderr checks exist
    When Blood runs each CLI invocation
    Then stdout, stderr, exit code and produced session file match the oracle

  @P0 @happy
  Scenario: RPC transcript fixtures match reference
    Given recorded RPC command/event transcripts and a mock provider exist
    When Blood replays commands over stdio RPC
    Then events, ids, error objects and session side effects match the golden transcript

