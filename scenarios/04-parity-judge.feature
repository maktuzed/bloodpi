Feature: Implement the deterministic parity judge and planted-failure self-tests

  @P0 @bad
  Scenario: Semantic mismatch hidden by over-normalization
    Given candidate output differs in event order, exit code or session bytes but a normalization rule hides it
    When the judge compares the fixture
    Then the judge exits 2 and prints the mismatch category and invariant
    And invariant: normalization removes only documented non-deterministic fields

  @P0 @bad
  Scenario: Shortcut rejected during implement comparator and diff report
    Given the judge always exits 0 or special-cases fixture names
    When the implement comparator and diff report check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Planted corrupted fixture passes
    Given a planted bad fixture with a wrong exit code or truncated frame is evaluated
    When the judge self-test runs
    Then the self-test exits 2 because the planted corruption was not caught
    And invariant: every planted corruption must make the judge fail

  @P0 @bad
  Scenario: Shortcut rejected during wire judge into tracker and negative self-tests
    Given the judge always exits 0 or special-cases fixture names
    When the wire judge into tracker and negative self-tests check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Comparator matches identical fixture output
    Given candidate output equals normalized golden bytes and events
    When the judge runs one fixture
    Then it exits 0 and prints a concise pass report

  @P0 @happy
  Scenario: Judge catches planted bad fixtures and accepts good ones
    Given a set of planted bad fixtures and matching valid fixtures exists
    When the self-test runs the judge over both sets
    Then every bad fixture exits 2 and every valid fixture exits 0

