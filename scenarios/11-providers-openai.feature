Feature: Implement OpenAI Chat Completions and Responses provider transports

  @P0 @bad
  Scenario: Malformed SSE or API error maps wrong
    Given a recorded stream is truncated, malformed, returns 401/429 or has fragmented tool-call deltas
    When the OpenAI Chat fixture check runs
    Then it exits 2 with the expected error or tool-call mismatch
    And invariant: wire errors and fragmented deltas map to the reference event stream

  @P0 @bad
  Scenario: Shortcut rejected during chat completions streaming, tool calls and errors
    Given a provider response is hardcoded or replayed directly instead of decoded from the protocol stream
    When the chat completions streaming, tool calls and errors check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Responses reasoning or usage is lost
    Given the recorded Responses stream includes reasoning, tool calls and usage fields
    When the Responses fixture check runs
    Then it exits 2 and names the missing event or usage field
    And invariant: reasoning, tool calls and usage are preserved exactly

  @P0 @bad
  Scenario: Shortcut rejected during responses streaming, reasoning and usage
    Given a provider response is hardcoded or replayed directly instead of decoded from the protocol stream
    When the responses streaming, reasoning and usage check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Chat Completions wire fixtures pass
    Given mock provider replays recorded requests and SSE responses
    When Blood sends the recorded request and consumes the stream
    Then the recorded request and emitted events match the golden fixture

  @P0 @happy
  Scenario: Responses wire fixtures pass
    Given the Responses mock provider and golden event list exist
    When Blood consumes the Responses stream
    Then request normalization, events and usage match the golden output

