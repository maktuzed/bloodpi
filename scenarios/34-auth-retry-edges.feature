Feature: Implement OAuth, subscriptions and provider failure/retry/idle edge parity

  @P0 @bad
  Scenario: Token leak or wrong refresh corrupts state
    Given OAuth fixtures cover login, refresh, logout, expired tokens and a canary secret in errors
    When the auth fixture check runs
    Then it exits 2 on leaked canary, wrong token state or corrupt credential store
    And invariant: credentials stay secret and auth state transitions match reference

  @P0 @bad
  Scenario: Shortcut rejected during oauth login/refresh/logout and credential store parity
    Given retry logic sleeps or loops differently from reference or hardcodes success
    When the oauth login/refresh/logout and credential store parity check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Wrong retry or duplicate request leaves half session
    Given fixtures return 401/429/5xx, malformed SSE, disconnect, idle timeout and abort at different phases
    When the provider edge check runs
    Then it exits 2 on wrong retry count/delay, duplicate request, missing terminal error or half-recorded turn
    And invariant: retries and failures match reference and preserve session integrity

  @P0 @bad
  Scenario: Shortcut rejected during provider error, retry, idle and abort edge parity
    Given retry logic sleeps or loops differently from reference or hardcodes success
    When the provider error, retry, idle and abort edge parity check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: OAuth flows and credential store match
    Given local OAuth stub server and credential fixtures exist
    When Blood performs login/refresh/logout against the stub
    Then state, requests, errors and redacted logs match the oracle with no canary leak

  @P0 @happy
  Scenario: Provider failure/retry/idle edge fixtures pass
    Given recorded mock server sequences and golden transcripts exist
    When Blood runs each error/retry sequence
    Then request counts, retry timing normalization, events and session state match the oracle

