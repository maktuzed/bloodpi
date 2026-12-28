Feature: WAVE-EXIT P2: prove interactive TUI MVP-2 end to end

  @P0 @bad
  Scenario: Interactive flow fails or pure mode spawns Node
    Given an end-to-end TUI flow fails, a frame budget misses or Node is spawned in pure mode
    When WAVE-EXIT P2 runs
    Then it exits 2 naming the failure and reopens affected tasks
    And invariant: interactive MVP-2 runs entirely on Blood with parity frames and budgets

  @P0 @bad
  Scenario: Shortcut rejected during interactive end-to-end flows and benchmarks
    Given the demo uses the reference pi binary instead of bloodpi
    When the interactive end-to-end flows and benchmarks check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Missing stage evidence or unrestored terminal
    Given evidence is incomplete or the terminal remains in raw/alt-screen after the demo
    When the stage exit check runs
    Then it exits 2 and blocks the stage
    And invariant: stage exit requires clean evidence and restored terminal state

  @P0 @bad
  Scenario: Shortcut rejected during stage gate evidence and owner demo
    Given the demo uses the reference pi binary instead of bloodpi
    When the stage gate evidence and owner demo check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Interactive MVP-2 e2e passes
    Given built candidate, complete TUI flows and bench fixtures exist
    When the gate runs headless startup into TUI, editing, sessions and rendering
    Then all golden flows, restore checks and benchmarks pass and evidence is recorded

  @P0 @happy
  Scenario: G24 opens with MVP-2 demo and evidence
    Given all P2 evidence and a pseudo-terminal harness exist
    When the gate records the demo transcript and opens G24
    Then acceptance evidence has command/result/limits and P3 becomes ready

