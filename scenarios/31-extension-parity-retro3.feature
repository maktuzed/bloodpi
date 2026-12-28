Feature: Run full extension integration parity, extension-mode bench and RETRO-3

  @P0 @bad
  Scenario: Any extension fixture diff, leak or unwanted host spawn
    Given an extension/package/MCP/codemode fixture fails, leaks a process or pure core spawns the host
    When the integration parity gate runs
    Then it exits 2 naming the failing fixture or unwanted host spawn
    And invariant: extension integration matches reference and host lifecycle is clean

  @P0 @bad
  Scenario: Shortcut rejected during full extension integration parity
    Given the extension benchmark measures an empty host or excludes startup cost
    When the full extension integration parity check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Extension regression over budget or open retro finding
    Given extension-host workload exceeds 1.0x reference or a retro finding is open
    When the extension bench/retro gate runs
    Then it exits 2 with the failing metric or open finding
    And invariant: extension-mode budget and retrospective closure block task 32

  @P0 @bad
  Scenario: Shortcut rejected during extension-mode benchmark and retro-3
    Given the extension benchmark measures an empty host or excludes startup cost
    When the extension-mode benchmark and retro-3 check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Full extension integration parity passes
    Given complete extension corpus and workload fixtures exist
    When Blood runs all integration fixtures and checks process/fd state
    Then all fixtures pass, no orphan host/fd remains and pure mode spawns no Node

  @P0 @happy
  Scenario: Extension-mode benchmark passes and RETRO-3 is clean
    Given extension workload fixtures and collected evidence exist
    When bench runs same host/corpus and retro profiles changed paths
    Then metrics satisfy budget and the retro records fixes, profiles and no open items

