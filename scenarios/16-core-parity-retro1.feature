Feature: Run the core parity corpus, benchmark core mode and hold RETRO-1

  @P0 @bad
  Scenario: Skipped fixture or missed core threshold passes
    Given a core fixture is skipped or a benchmark exceeds its threshold
    When the core checkpoint runs
    Then the checkpoint exits 2 and lists the skipped fixture or missed metric
    And invariant: all mandatory core fixtures run and thresholds are enforced

  @P0 @bad
  Scenario: Shortcut rejected during core parity and performance checkpoint
    Given the retrospective skips profiling or weakens a failing fixture
    When the core parity and performance checkpoint check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Open retrospective finding remains
    Given a prior finding, regression or profiling gap is left open
    When the retrospective gate runs
    Then the gate exits 2 and blocks task 17
    And invariant: no open finding survives a retrospective

  @P0 @bad
  Scenario: Shortcut rejected during retro-1 audit and fixes
    Given the retrospective skips profiling or weakens a failing fixture
    When the retro-1 audit and fixes check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Core parity and core benchmark pass
    Given the complete core fixture set and bench corpus exist
    When Blood runs parity and core benchmarks with no Node host
    Then all fixtures pass, pure-core check confirms no host spawn, and all core metrics meet thresholds

  @P0 @happy
  Scenario: RETRO-1 clean with profiling evidence
    Given task 01..15 evidence, benchmark data and review notes exist
    When the team profiles changed paths, fixes findings and rechecks
    Then the retro record lists findings, fixes, profiling before/after and no open items

