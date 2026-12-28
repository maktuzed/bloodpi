Feature: Implement the full extension API bridge: events, hooks, tools, commands, providers and ctx

  @P0 @bad
  Scenario: Hook ordering or registration mismatch
    Given a synthetic extension registers hooks, a tool, a command and a provider and the event sequence is exercised
    When the API matrix check runs
    Then it exits 2 on missing hook, wrong order, schema mismatch or wrong provider dispatch
    And invariant: all documented extension registration and hook semantics match reference

  @P0 @bad
  Scenario: Shortcut rejected during hooks, events, tools, commands and providers registration
    Given the bridge exposes only a hardcoded API subset or forks extension semantics
    When the hooks, events, tools, commands and providers registration check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Context call mutates wrong session or hangs
    Given an extension invokes ctx session/model/ui/status/waitForIdle/sendUserMessage and throws in a hook
    When the ctx API check runs
    Then it exits 2 on wrong session state, hang, lost error or leaked state
    And invariant: ctx calls affect only the active session and errors propagate like reference

  @P0 @bad
  Scenario: Shortcut rejected during context/session/model/ui/status calls and error propagation
    Given the bridge exposes only a hardcoded API subset or forks extension semantics
    When the context/session/model/ui/status calls and error propagation check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Hooks, events, registrations and providers match
    Given the synthetic API matrix extension and reference transcripts exist
    When both reference and bloodpi run it through the compatibility host
    Then event ordering, tool schemas, command and provider behavior match the oracle

  @P0 @happy
  Scenario: Context API and error propagation match
    Given synthetic extensions exercising ctx calls and thrown errors exist
    When Blood and reference run the extensions with scripted inputs
    Then state changes, events, returned values and error surfaces match the oracle

