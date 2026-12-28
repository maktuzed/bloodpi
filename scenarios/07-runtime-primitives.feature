Feature: Implement Blood runtime primitives: JSON, filesystem, process and redacted logging

  @P0 @bad
  Scenario: Malformed JSON accepted or crashes
    Given invalid JSON or a hostile path is passed to the primitive
    When the JSON/fs unit check runs
    Then the primitive returns the structured error class and the check exits 2 for silent acceptance
    And invariant: malformed input never crashes the process or is accepted as valid

  @P0 @bad
  Scenario: Shortcut rejected during json parser/serializer and path/fs helpers
    Given a primitive hardcodes fixture input instead of parsing real data
    When the json parser/serializer and path/fs helpers check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Subprocess secrets leak into logs
    Given a canary secret is present in environment, arguments or tool output
    When the logging and process check runs
    Then the check exits 2 and reports the leaked canary
    And invariant: credentials and secrets never appear in logs or error output

  @P0 @bad
  Scenario: Shortcut rejected during process execution and redacted logging
    Given a primitive hardcodes fixture input instead of parsing real data
    When the process execution and redacted logging check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: JSON and filesystem helpers process real inputs
    Given valid and invalid JSON and path fixtures are provided
    When the parser/serializer and path helpers run
    Then valid data round-trips and invalid data returns documented structured errors

  @P0 @happy
  Scenario: Subprocess output captured with redaction
    Given a child process prints stdout/stderr and exits with a known code
    When the process helper captures output and logs an event
    Then exit code, streams and redacted log match the contract

