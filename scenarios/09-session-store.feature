Feature: Implement the session model, JSONL parser/writer, migrations and branch tree

  @P0 @bad
  Scenario: Partial write on crash or ENOSPC
    Given a session write is interrupted by kill -9 or runs on a full/read-only filesystem
    When the session durability check runs
    Then the check exits 2 unless the old file remains valid or the new file is complete and valid
    And invariant: session writes never leave a truncated or corrupt file

  @P0 @bad
  Scenario: Shortcut rejected during read/write all entry types with atomic writes
    Given session files are normalized into a new format or oracle fixtures are edited
    When the read/write all entry types with atomic writes check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Malformed or legacy session is dropped silently
    Given a truncated, malformed or older-version session fixture is loaded
    When the session oracle test runs
    Then it exits 2 and emits the reference diagnostic without rewriting the file
    And invariant: invalid input never corrupts state or silently drops entries

  @P0 @bad
  Scenario: Shortcut rejected during resume, fork, tree, labels and legacy migration
    Given session files are normalized into a new format or oracle fixtures are edited
    When the resume, fork, tree, labels and legacy migration check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: All session entry types round-trip atomically
    Given golden sessions with messages, tools, thinking, compaction, labels and custom entries exist
    When Blood reads and rewrites them through the session store
    Then normalized output matches the golden files and the durability check passes

  @P0 @happy
  Scenario: Resume, fork, tree and migration match oracle
    Given valid legacy sessions and golden resume/fork histories are available
    When Blood migrates or traverses them and writes derived sessions
    Then session bytes, tree nodes, labels and diagnostics match the oracle

