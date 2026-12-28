Feature: Run TUI golden/scripted parity, frame timing benchmark and RETRO-2

  @P0 @bad
  Scenario: Any frame diff or skipped scripted scenario
    Given a scripted TUI scenario is skipped or a golden cell differs
    When the TUI parity gate runs
    Then it exits 2 and reports the scenario and first diff
    And invariant: all scripted TUI flows run and match reference

  @P0 @bad
  Scenario: Shortcut rejected during tui golden and scripted parity
    Given the benchmark excludes slow interactions or normalizes away meaningful frame differences
    When the tui golden and scripted parity check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: p95 frame over budget or retrospective finding open
    Given p95 frame time exceeds the threshold or a retrospective finding remains open
    When the TUI perf/retro gate runs
    Then it exits 2 and records the failing metric or open finding
    And invariant: TUI performance and retrospective closure block task 24

  @P0 @bad
  Scenario: Shortcut rejected during frame timing benchmark and retro-2
    Given the benchmark excludes slow interactions or normalizes away meaningful frame differences
    When the frame timing benchmark and retro-2 check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: TUI golden and scripted parity passes
    Given complete TUI golden corpus and scripted key sequences exist
    When Blood runs all scripted flows in a pseudo-terminal
    Then all frames, final states and exit codes match the oracle

  @P0 @happy
  Scenario: TUI p95 benchmark passes and RETRO-2 is clean
    Given TUI workloads and collected evidence exist
    When the benchmark measures median/p95 on the same host and the retro profiles paths
    Then p95 meets threshold and the retro records fixes, profiles and no open items

