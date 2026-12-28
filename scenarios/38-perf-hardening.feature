Feature: Performance hardening: profiling, PGO/LTO release build and strict bench gate

  @P0 @bad
  Scenario: Any core metric misses threshold or regresses
    Given the strict bench gate measures cold start, RSS, session load, TUI p95 and loop overhead
    When the strict benchmark runs
    Then it exits 2 and reports the metric, measured value and threshold
    And invariant: every metric meets its budget with recorded before/after profiling evidence

  @P0 @bad
  Scenario: Shortcut rejected during profile hot paths and reach nfr-03 thresholds
    Given the benchmark compares cached output or tweaks thresholds to pass
    When the profile hot paths and reach nfr-03 thresholds check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Build non-reproducible or planted-slow passes
    Given the release build is repeated or a planted-slow candidate is benchmarked
    When the release/bench self-test runs
    Then it exits 2 on build hash mismatch, planted-slow pass or missing threshold check
    And invariant: release builds are reproducible and the gate cannot pass a slowed binary

  @P0 @bad
  Scenario: Shortcut rejected during release pgo/lto build, reproducibility and planted-slow self-test
    Given the benchmark compares cached output or tweaks thresholds to pass
    When the release pgo/lto build, reproducibility and planted-slow self-test check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Core metrics satisfy NFR-03
    Given release candidate binary and strict benchmark corpus exist
    When the gate measures reference vs candidate on the same host
    Then median measurements meet all thresholds and profiling deltas are recorded

  @P0 @happy
  Scenario: Reproducible release build and planted-slow rejection pass
    Given two clean release builds and a planted-slow binary exist
    When both builds are hashed and the gate runs normal/planted modes
    Then hashes match, normal exits 0 and planted-slow exits 2 with the failing metric

