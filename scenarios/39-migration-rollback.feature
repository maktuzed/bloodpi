Feature: Implement migration, rollback, launcher, documentation sync and real pi-kit session check

  @P0 @bad
  Scenario: Rollback requires migration or loses data
    Given bloodpi writes settings and sessions, then the launcher switches back to reference pi
    When the rollback check runs
    Then it exits 2 if reference pi cannot open them, conversion is required or any file is lost/changed unexpectedly
    And invariant: rollback is in-place, lossless and needs no format migration

  @P0 @bad
  Scenario: Shortcut rejected during launcher switch and in-place rollback on shared data
    Given rollback deletes or rewrites files or tests run only on a fresh copy
    When the launcher switch and in-place rollback on shared data check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Docs/contracts stale or secret leak in artifacts
    Given a real pi-kit session runs, docs/contracts are compared with oracle behavior and a secret canary scan runs
    When the docs/security check runs
    Then it exits 2 on stale contract/doc, failed pi-kit flow or leaked canary
    And invariant: documentation matches implemented behavior and no secret appears in artifacts

  @P0 @bad
  Scenario: Shortcut rejected during real pi-kit session, docs/contracts sync and secret scan
    Given rollback deletes or rewrites files or tests run only on a fresh copy
    When the real pi-kit session, docs/contracts sync and secret scan check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: In-place rollback on shared ~/.pi data passes
    Given a populated temp HOME with reference sessions/settings exists
    When bloodpi and reference pi run against it through the launcher
    Then both open/write sessions and reference pi reads bloodpi output without conversion

  @P0 @happy
  Scenario: Real pi-kit session and docs/security checks pass
    Given pi-kit, docs and canary fixtures exist
    When Blood runs the real pi-kit session and scans outputs/docs
    Then flow matches reference, docs/contracts are in sync and canary scan is clean

