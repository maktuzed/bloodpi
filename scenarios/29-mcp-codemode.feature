Feature: Implement MCP and codemode compatibility through unmodified upstream packages

  @P0 @bad
  Scenario: MCP server failure or hang leaks child or hangs core
    Given an MCP fixture server returns an error, hangs or closes unexpectedly
    When the MCP lifecycle check runs
    Then it exits 2 on hung core, leaked child/fd or wrong diagnostic
    And invariant: MCP failures are bounded and cleanly terminate the server process

  @P0 @bad
  Scenario: Shortcut rejected during mcp stdio/http client, tool exposure and lifecycle
    Given MCP or codemode is replaced by native stubs that skip the upstream packages
    When the mcp stdio/http client, tool exposure and lifecycle check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Codemode timeout or syntax error mishandled
    Given a codemode fixture runs valid code, throws, times out or returns non-JSON output
    When the codemode check runs
    Then it exits 2 on wrong result/error, host leak or timeout not enforced
    And invariant: codemode execution is bounded and errors match reference

  @P0 @bad
  Scenario: Shortcut rejected during codemode quickjs-wasi execution and errors
    Given MCP or codemode is replaced by native stubs that skip the upstream packages
    When the codemode quickjs-wasi execution and errors check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: MCP tools and lifecycle match reference
    Given local stdio and HTTP MCP fixture servers exist
    When reference and bloodpi connect, list/call tools and stop servers
    Then tool lists, results, errors and process cleanup match the oracle

  @P0 @happy
  Scenario: Codemode results and errors match
    Given codemode fixture tasks covering success and failure exist
    When Blood runs them through the unmodified upstream package in the host
    Then outputs, errors, timeout behavior and resource cleanup match the oracle

