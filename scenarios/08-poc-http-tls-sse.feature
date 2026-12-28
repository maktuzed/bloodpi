Feature: PoC: Blood HTTP/TLS/SSE streaming to a mock OpenAI-compatible provider

  @P0 @bad
  Scenario: Truncated TLS or SSE frame accepted
    Given the mock server sends a truncated TLS record or incomplete SSE event and closes
    When the PoC stream check runs
    Then the PoC exits 2 with an incomplete-stream error and closes resources
    And invariant: incomplete stream data is never reported as a complete response

  @P0 @bad
  Scenario: Shortcut rejected during http/tls client with incremental sse parser
    Given the PoC reads a canned response from disk instead of reading the HTTP socket
    When the http/tls client with incremental sse parser check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Abort or disconnect leaks a process or hangs
    Given the stream is aborted mid-response or the mock server drops the connection
    When the PoC abort check runs with a timeout
    Then the PoC emits a terminal abort/disconnect error and exits 2 or 0 per fixture without leaking a child or fd
    And invariant: abort and disconnect always terminate the stream and free resources

  @P0 @bad
  Scenario: Shortcut rejected during streaming tool-call deltas, abort and disconnect cleanup
    Given the PoC reads a canned response from disk instead of reading the HTTP socket
    When the streaming tool-call deltas, abort and disconnect cleanup check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Mock provider streams a complete SSE response
    Given a local mock OpenAI-compatible TLS server is configured
    When the PoC sends one request and parses the streamed chunks
    Then the parsed event list and usage match the fixture and the PoC exits 0

  @P0 @happy
  Scenario: Abort emits terminal error and closes transport
    Given an in-flight mock stream is available
    When the test aborts it and inspects the event stream and process state
    Then the terminal error matches the contract, the socket closes and no orphan remains

