Feature: Implement Linux, macOS and Windows platform adapters

  @P0 @bad
  Scenario: Platform command error or path mismatch
    Given each platform fixture exercises clipboard, terminal escapes, shell selection and paths
    When the platform adapter check runs
    Then it exits 2 on wrong escape/command/path or leaked secret
    And invariant: platform behavior matches reference and failures degrade safely

  @P0 @bad
  Scenario: Shortcut rejected during clipboard, terminal, shell and path adapters
    Given Linux-only code paths are reported as cross-platform support
    When the clipboard, terminal, shell and path adapters check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Kill/shutdown leaves orphan or wrong exit
    Given a child process is interrupted, terminal closes or shutdown is requested
    When the lifecycle check runs
    Then it exits 2 on orphan child, missing graceful restore or wrong exit code
    And invariant: every shutdown path reaps children and restores terminal state

  @P0 @bad
  Scenario: Shortcut rejected during process/signal lifecycle and graceful fallback
    Given Linux-only code paths are reported as cross-platform support
    When the process/signal lifecycle and graceful fallback check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Platform adapters match reference fixtures
    Given recorded platform command/terminal fixtures exist per OS
    When adapter layer runs against the fixtures
    Then commands, paths, escapes and fallback diagnostics match the oracle

  @P0 @happy
  Scenario: Lifecycle and graceful fallback match
    Given signal/shutdown fixtures and a child-process harness exist
    When the platform layer runs shutdown scenarios
    Then child cleanup, terminal restore and exit status match the oracle

