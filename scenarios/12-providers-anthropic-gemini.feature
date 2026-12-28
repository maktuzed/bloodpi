Feature: Implement Anthropic Messages and Gemini provider transports

  @P0 @bad
  Scenario: Anthropic stream/tool/image mismatch
    Given a recorded Anthropic fixture contains tool_use deltas, images or an API error
    When the Anthropic fixture check runs
    Then it exits 2 and reports the mismatched event or error class
    And invariant: Anthropic tool calls, images and errors match wire fixtures

  @P0 @bad
  Scenario: Shortcut rejected during anthropic messages streaming and tool use
    Given the provider driver hardcodes fixture outputs or skips stream decoding
    When the anthropic messages streaming and tool use check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Gemini function call or usage mismatch
    Given a recorded Gemini stream contains functionCall deltas, usage or an error status
    When the Gemini fixture check runs
    Then it exits 2 and names the missing or malformed field
    And invariant: Gemini tool calls, usage and error mapping match reference

  @P0 @bad
  Scenario: Shortcut rejected during gemini streaming, function calls and errors
    Given the provider driver hardcodes fixture outputs or skips stream decoding
    When the gemini streaming, function calls and errors check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Anthropic fixtures pass
    Given recorded request and SSE streams are configured on a mock server
    When Blood consumes the Anthropic stream
    Then the emitted events, usage and request match the golden fixture

  @P0 @happy
  Scenario: Gemini fixtures pass
    Given recorded Gemini request and stream fixtures exist
    When Blood sends and consumes the fixture
    Then request mapping, events and usage match the golden output

