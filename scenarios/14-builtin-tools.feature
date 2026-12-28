Feature: Implement built-in tools bash, read, edit, write, grep, find and ls

  @P0 @bad
  Scenario: Truncation or image read differs from reference
    Given a fixture has very large stdout, non-zero exit, timeout or an image file passed to read
    When the tool parity check runs
    Then it exits 2 on truncation marker, image block or exit-code mismatch
    And invariant: large outputs and images preserve reference format and limits

  @P0 @bad
  Scenario: Shortcut rejected during bash, read, image and truncation parity
    Given a tool returns canned output from a fixture instead of executing the real operation
    When the bash, read, image and truncation parity check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Failed edit/write mutates the target
    Given an edit precondition fails or a write hits a read-only target
    When the file-state safety check runs
    Then it exits 2 if the target changed or a partial file exists, and returns the reference error
    And invariant: failed mutations leave files byte-identical to before

  @P0 @bad
  Scenario: Shortcut rejected during edit, write, grep, find, ls semantics and safety
    Given a tool returns canned output from a fixture instead of executing the real operation
    When the edit, write, grep, find, ls semantics and safety check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: bash, read, image and truncation fixtures pass
    Given a temp workspace with text, binary/image and large-output fixtures exists
    When Blood executes the tools on the real workspace
    Then tool outputs, image blocks and diagnostics match the oracle

  @P0 @happy
  Scenario: edit, write, grep, find and ls match reference
    Given workspace fixtures with mutable, read-only and nested files exist
    When Blood runs edit/write/grep/find/ls
    Then outputs, exit codes, file contents and permission errors match the oracle

