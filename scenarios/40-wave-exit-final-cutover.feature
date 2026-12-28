Feature: WAVE-EXIT P4: final audit, acceptance and cutover

  @P0 @bad
  Scenario: Uncovered requirement or failing gate blocks acceptance
    Given a requirement, scenario, constraint or tree node is uncovered, skipped or mismatched
    When the final audit runs the full oracle, gate and coverage matrix
    Then it exits 2 and reopens the owning task for every discrepancy
    And invariant: done is claimed only after every audit item is observed and clean

  @P0 @bad
  Scenario: Shortcut rejected during card/tz/scenario/constraint audit and full suite
    Given the audit claims done without running commands or skips the final audit task
    When the card/tz/scenario/constraint audit and full suite check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Cutover unverified or rollback incomplete
    Given the release candidate is switched in and then rolled back on shared state
    When the cutover/rollback check runs
    Then it exits 2 on incomplete rollback, data loss or missing release evidence
    And invariant: cutover is reversible and release evidence is complete

  @P0 @bad
  Scenario: Shortcut rejected during cutover, rollback verification and release evidence
    Given the audit claims done without running commands or skips the final audit task
    When the cutover, rollback verification and release evidence check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Final audit passes with full evidence
    Given all prior evidence, built candidate, oracle and bench harness exist
    When the audit executes every gate and maps card/TZ/scenarios/tree to observed results
    Then docs/audit.md records zero discrepancies and all commands/results/limits

  @P0 @happy
  Scenario: Cutover and rollback accepted, G40 opens
    Given signed-off release candidate and shared-state fixture exist
    When the gate switches to bloodpi, checks functionality, rolls back to reference pi and records evidence
    Then both directions pass, all evidence is present and G40 opens the final release gate

