Feature: WAVE-EXIT P3: prove drop-in MVP-3 with unmodified pi-kit, MCP and codemode

  @P0 @bad
  Scenario: Any session/command/tool/UI diff or extension edit needed
    Given an end-to-end flow uses pi-kit/MCP/codemode with a diff, missing event or modified extension
    When WAVE-EXIT P3 runs
    Then it exits 2 and reopens affected tasks
    And invariant: MVP-3 covers unmodified compatibility across all supported modes

  @P0 @bad
  Scenario: Shortcut rejected during drop-in end-to-end with unmodified pi-kit, mcp and codemode
    Given the gate uses modified pi-kit or the reference binary
    When the drop-in end-to-end with unmodified pi-kit, mcp and codemode check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Missing evidence or broken rollback
    Given stage evidence is incomplete or shared-state rollback fails
    When the stage exit check runs
    Then it exits 2 and blocks P4
    And invariant: stage exit requires complete evidence and untouched user data

  @P0 @bad
  Scenario: Shortcut rejected during stage gate evidence and owner demo
    Given the gate uses modified pi-kit or the reference binary
    When the stage gate evidence and owner demo check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Drop-in MVP-3 end-to-end passes
    Given frozen pi-kit, package/MCP fixtures and scripted sessions exist
    When the gate runs full e2e in core-only and extension modes
    Then all fixtures, frames, transcripts and benchmarks pass with evidence recorded

  @P0 @happy
  Scenario: G32 opens with MVP-3 demo and evidence
    Given all P3 evidence and a shared-state temp fixture exist
    When the gate records demo output and opens G32
    Then acceptance evidence lists command/result/limits and P4 becomes ready

