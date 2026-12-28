Feature: PoC: load an unmodified TypeScript extension via the Node compatibility host over authenticated Blood RPC

  @P0 @bad
  Scenario: Unauthenticated connection accepted or orphan host remains
    Given a rogue local process connects without the token or the host is killed mid-session
    When the bridge security/lifecycle test runs
    Then it exits 2 on accepted unauthenticated input, orphan process or leaked token
    And invariant: bridge is local authenticated only and shutdown leaves no orphan host

  @P0 @bad
  Scenario: Shortcut rejected during authenticated local bridge and host lifecycle
    Given the host fakes the extension result or writes session files directly
    When the authenticated local bridge and host lifecycle check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Extension needs edits or hook effect missing
    Given an unmodified upstream example extension registers a hook/tool/command and loads via the host
    When the PoC extension check runs
    Then it exits 2 if the extension source was modified or the observable effect differs from reference
    And invariant: extension code runs unmodified and its observable effect matches reference

  @P0 @bad
  Scenario: Shortcut rejected during unmodified upstream extension hook, tool and command
    Given the host fakes the extension result or writes session files directly
    When the unmodified upstream extension hook, tool and command check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Bridge handshake and lifecycle pass
    Given a local test harness offers valid and invalid bridge clients
    When Blood spawns the host and the test performs/handshakes/closes it
    Then valid client works, invalid is rejected, shutdown closes host and fds cleanly

  @P0 @happy
  Scenario: Unmodified extension effect matches reference
    Given reference pi and host load the same extension with recorded inputs
    When Blood runs the extension through the bridge and compares events
    Then hook invocation, tool result and command output match the reference transcript

