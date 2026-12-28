Feature: Run the extension corpus: pi-kit, upstream examples, synthetic API matrix and failures

  @P0 @bad
  Scenario: Any extension needs edits or shows a behavior diff
    Given pi-kit or an upstream example extension is loaded from its unmodified source
    When the extension corpus check runs
    Then it exits 2 if source hashes differ from the frozen copy or any event/tool/command differs
    And invariant: extensions run byte-for-byte unmodified and match reference behavior

  @P0 @bad
  Scenario: Shortcut rejected during pi-kit and upstream examples unmodified
    Given the corpus skips failing cases or silently patches extensions in a temp copy
    When the pi-kit and upstream examples unmodified check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Host crash corrupts session or diagnostic differs
    Given a synthetic extension throws, crashes the host, hangs past timeout or returns invalid data
    When the failure corpus check runs
    Then it exits 2 on session corruption, leaked process, core crash or wrong diagnostic
    And invariant: host failures never corrupt core/session and diagnostics match reference

  @P0 @bad
  Scenario: Shortcut rejected during synthetic api, failure, crash and timeout corpus
    Given the corpus skips failing cases or silently patches extensions in a temp copy
    When the synthetic api, failure, crash and timeout corpus check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: pi-kit and upstream extensions pass unmodified
    Given frozen unmodified copies of pi-kit and upstream examples exist
    When Blood and reference run each extension with recorded inputs
    Then source hashes, events, tools, commands and outputs match the oracle

  @P0 @happy
  Scenario: Synthetic failures and crash isolation match
    Given failure-injection extensions and reference transcripts exist
    When Blood runs each failure case and inspects session/host state
    Then diagnostics, isolation and post-failure session bytes match the oracle

