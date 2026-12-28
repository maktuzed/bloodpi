Feature: Implement the honest bench gate, baseline and planted-slow failure

  @P0 @bad
  Scenario: Reference and candidate run different workloads
    Given bench runner feeds different fixture inputs or host settings to reference and candidate
    When baseline validation runs
    Then the gate exits 2 and reports the workload mismatch
    And invariant: both sides always execute the identical corpus and measurement procedure

  @P0 @bad
  Scenario: Shortcut rejected during implement bench runner and same-host baseline
    Given the bench gate compares cached outputs or changes thresholds to pass
    When the implement bench runner and same-host baseline check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Planted slow candidate exits 0
    Given a candidate is forced slower than the threshold or emits mismatched checksums
    When the bench gate runs
    Then the gate exits 2 with the failing metric and threshold
    And invariant: a slow or broken candidate can never pass the gate

  @P0 @bad
  Scenario: Shortcut rejected during enforce thresholds and planted-slow self-test
    Given the bench gate compares cached outputs or changes thresholds to pass
    When the enforce thresholds and planted-slow self-test check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Bench runner records same-host baseline
    Given reference and candidate commands and corpus are configured
    When the runner measures cold start, RSS, session load, loop overhead and shutdown
    Then the baseline JSON contains median-of-five values, commands and limits

  @P0 @happy
  Scenario: Normal candidate passes and planted slow candidate fails
    Given a passing candidate and a planted-slow candidate are available
    When the gate runs both modes
    Then normal mode exits 0 with recorded metrics and planted mode exits 2

