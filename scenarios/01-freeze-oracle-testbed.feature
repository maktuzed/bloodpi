Feature: Freeze reference oracle pi 1.12.0 and testbed

  @P0 @bad
  Scenario: Missing reference binary
    Given the installed pi 1.12.0 path is absent or changed
    When oracle bootstrap runs
    Then bootstrap exits 2 and names the missing or mismatched oracle path
    And invariant: oracle bootstrap never falls back to another pi version

  @P0 @bad
  Scenario: Shortcut rejected during pin reference binary and runtime
    Given a hardcoded version string is substituted for reading the frozen oracle
    When the pin reference binary and runtime check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Oracle invocation leaks environment
    Given the oracle is invoked with ambient API keys or changing cwd
    When the testbed runs a fixture twice
    Then the testbed exits 2 on non-identical normalized output
    And invariant: oracle invocations isolate environment and cwd and stay reproducible

  @P0 @bad
  Scenario: Shortcut rejected during record deterministic oracle invocation
    Given a hardcoded version string is substituted for reading the frozen oracle
    When the record deterministic oracle invocation check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Reference pinned from the real install
    Given installed pi 1.12.0 and its Node runtime are available
    When oracle bootstrap records path, version and package hashes
    Then the oracle manifest contains verified immutable metadata and the probe exits 0

  @P0 @happy
  Scenario: Oracle runs a fixture twice identically
    Given clean environment and fixed working directory are set
    When the testbed runs one probe fixture twice
    Then both runs produce identical normalized output and exit 0

