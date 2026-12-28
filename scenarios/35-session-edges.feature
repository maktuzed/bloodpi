Feature: Harden compaction and long-session edge cases

  @P0 @bad
  Scenario: Compaction loses tool result or duplicates messages
    Given a long fixture triggers overflow/forced compaction and fork/replay with large outputs/images
    When the compaction parity check runs
    Then it exits 2 on missing tool result, duplicate message, wrong summary or session diff
    And invariant: compaction preserves every message invariant and matches reference session output

  @P0 @bad
  Scenario: Shortcut rejected during overflow, forced compaction, fork/replay and large payloads
    Given session edge tests use tiny happy-only fixtures
    When the overflow, forced compaction, fork/replay and large payloads check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Concurrent/crash/ENOSPC corrupts or loses session
    Given two sessions run concurrently, the process is killed mid-write or the disk is full
    When the recovery/soak check runs
    Then it exits 2 on corrupt/truncated session, lost acknowledged event or resource leak, leaving only valid files
    And invariant: recovery never loses acknowledged data and leaves old or new valid files

  @P0 @bad
  Scenario: Shortcut rejected during concurrency, crash recovery, malformed legacy files and soak
    Given session edge tests use tiny happy-only fixtures
    When the concurrency, crash recovery, malformed legacy files and soak check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Compaction and large-payload edge fixtures pass
    Given long transcript fixtures and golden compacted sessions exist
    When Blood replays and compacts them
    Then normalized session bytes, events and invariants match the oracle

  @P0 @happy
  Scenario: Concurrency, crash recovery and soak pass
    Given concurrent/crash/ENOSPC fixtures and soak workload exist
    When Blood runs them and inspects files/fds/processes
    Then all sessions remain valid, acknowledged data is present and soak metrics stay bounded

