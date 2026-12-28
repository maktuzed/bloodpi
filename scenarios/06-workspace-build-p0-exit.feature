Feature: Create the Blood workspace scaffold, offline build system and WAVE-EXIT P0

  @P0 @bad
  Scenario: Build needs network or writes outside workspace
    Given the build is run in an offline environment or checks write paths
    When scripts/build.sh runs
    Then the build exits 2 naming the missing offline dependency or forbidden output path
    And invariant: dev/release builds are offline and remain inside the workspace

  @P0 @bad
  Scenario: Shortcut rejected during blood project scaffold and two-tier offline build
    Given the build script writes outside bloodpi or edits the oracle
    When the blood project scaffold and two-tier offline build check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Gate passes on a partial corpus
    Given a required oracle, judge or bench fixture is skipped
    When WAVE-EXIT P0 runs
    Then the gate exits 2 and lists the missing fixture or check
    And invariant: stage exit covers the whole P0 corpus and fails closed

  @P0 @bad
  Scenario: Shortcut rejected during ci harness and p0 wave-exit gate
    Given the build script writes outside bloodpi or edits the oracle
    When the ci harness and p0 wave-exit gate check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Blood scaffold builds in dev and release modes
    Given Blood 0.0.25 toolchain is installed locally
    When scripts/build.sh builds the scaffold binary in both modes
    Then both builds exit 0 and produce the expected binary artifacts

  @P0 @happy
  Scenario: P0 gate passes with MVP-0 evidence
    Given the full P0 oracle corpus, judge and bench baseline exist
    When scripts/ci.sh runs all P0 checks and records the stage result
    Then all checks pass, MVP-0 demo runs, and G06 opens

