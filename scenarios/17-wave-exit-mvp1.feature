Feature: WAVE-EXIT P1: prove headless MVP-1 end to end

  @P0 @bad
  Scenario: Any headless fixture fails or Node host is spawned
    Given an end-to-end headless scenario fails, a golden is skipped or the pure mode spawns Node
    When WAVE-EXIT P1 runs
    Then it exits 2 naming the failing scenario or host spawn
    And invariant: headless MVP-1 covers every core fixture in pure-Blood mode

  @P0 @bad
  Scenario: Shortcut rejected during headless end-to-end scenarios and benchmarks
    Given the gate passes on a subset or pre-recorded output
    When the headless end-to-end scenarios and benchmarks check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Missing evidence or corrupted rollback data
    Given stage evidence is absent or a shared session was mutated in place
    When the stage exit check runs
    Then it exits 2 and reopens affected tasks
    And invariant: stage exit is evidence-backed and leaves user data unchanged

  @P0 @bad
  Scenario: Shortcut rejected during stage gate evidence and owner demo
    Given the gate passes on a subset or pre-recorded output
    When the stage gate evidence and owner demo check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Headless MVP-1 end-to-end passes
    Given built candidate, full P1 corpus and recorded core provider fixtures are ready
    When the gate runs CLI/RPC/session/tool/provider e2e and core benchmarks
    Then all fixtures and benchmarks pass without Node; evidence is recorded

  @P0 @happy
  Scenario: G17 opens with MVP-1 demo and evidence
    Given all P1 evidence and a temp shared-state fixture exist
    When the gate writes the demo transcript and opens G17
    Then the acceptance record lists commands, observed results and limits, and P2 becomes ready

