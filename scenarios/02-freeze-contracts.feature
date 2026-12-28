Feature: Freeze CLI, RPC, session, tools, provider, extension, TUI and performance contracts

  @P0 @bad
  Scenario: Missing reference command in contract
    Given a reference flag, RPC command, session entry or tool behavior is omitted from the contract
    When contract completeness check compares contracts with recorded reference help/transcripts
    Then the contract check exits 2 and names the missing surface
    And invariant: every observed reference surface is documented before implementation

  @P0 @bad
  Scenario: Shortcut rejected during capture cli, rpc, session and tool contracts
    Given a contract field is edited to match candidate behavior instead of the oracle
    When the capture cli, rpc, session and tool contracts check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Unobserved behavior invented in contract
    Given a contract asserts behavior not observed in the reference or oracle fixtures
    When contract review runs
    Then review exits 2 and flags the unsupported claim
    And invariant: contracts contain only reference-backed behavior or marked assumptions

  @P0 @bad
  Scenario: Shortcut rejected during capture provider, extension bridge, tui, perf and security contracts
    Given a contract field is edited to match candidate behavior instead of the oracle
    When the capture provider, extension bridge, tui, perf and security contracts check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: CLI, RPC, session and tools contracts captured
    Given reference help, transcripts and session fixtures are available
    When contract files are generated and reviewed against oracle observations
    Then all required sections exist with documented error and invariant rules

  @P0 @happy
  Scenario: Provider, extension, TUI, perf and security contracts captured
    Given provider wire fixtures, TUI docs, extension examples and measured baseline exist
    When contract files are written and validated
    Then every contract names its source evidence and failure rules

