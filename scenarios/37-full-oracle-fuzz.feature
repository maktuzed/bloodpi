Feature: Run the full oracle corpus, fuzz and negative/long-run suite

  @P0 @bad
  Scenario: Any skip/fail or crash on malformed input
    Given the full fixture manifest is run including fuzz/negative cases
    When the full oracle gate runs
    Then it exits 2 on skipped/failed fixture, crash, hang or leaked secret
    And invariant: every mandatory fixture runs and malformed input fails safely

  @P0 @bad
  Scenario: Shortcut rejected during full corpus and malformed/fuzz inputs
    Given the corpus filters out failing fixtures
    When the full corpus and malformed/fuzz inputs check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: FD/thread/memory leak or orphan process
    Given a soak workload runs repeated sessions and injected host/provider failures
    When the soak/resource check runs
    Then it exits 2 on unbounded fds/threads/RSS, orphan process or degraded latency
    And invariant: resources stay bounded and shutdown leaves no orphans

  @P0 @bad
  Scenario: Shortcut rejected during long-run soak, failure injection and resource bounds
    Given the corpus filters out failing fixtures
    When the long-run soak, failure injection and resource bounds check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Full oracle and fuzz suite passes
    Given complete manifest and fuzz inputs are present
    When Blood runs the full suite and compares outputs
    Then all fixtures pass, fuzz inputs return structured errors and no canary leaks

  @P0 @happy
  Scenario: Soak and resource checks pass
    Given soak workload, host-failure injector and resource probes exist
    When the suite runs the soak and inspects process/fd/memory metrics
    Then all probes stay within bounds, no orphan remains and results match the contract

