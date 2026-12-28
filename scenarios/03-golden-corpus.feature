Feature: Build the golden oracle corpus for headless, session, provider, TUI and extension behavior

  @P0 @bad
  Scenario: Fixture depends on live network
    Given a corpus fixture calls a live provider or external network
    When the offline corpus replay check runs
    Then the corpus check exits 2 and names the network-dependent fixture
    And invariant: every golden fixture replays offline from recorded inputs

  @P0 @bad
  Scenario: Shortcut rejected during record headless, session, tool and provider fixtures
    Given fixture output is copied from a hand-written expectation instead of a reference run
    When the record headless, session, tool and provider fixtures check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Non-deterministic golden frame
    Given a TUI golden contains volatile timestamps, cursor blink or host-specific temp paths
    When normalization check runs on the corpus
    Then the check exits 2 and reports the unstable field
    And invariant: normalization only strips documented non-deterministic fields

  @P0 @bad
  Scenario: Shortcut rejected during record tui frames, extension examples and negative cases
    Given fixture output is copied from a hand-written expectation instead of a reference run
    When the record tui frames, extension examples and negative cases check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Headless, session, tools and provider fixtures recorded
    Given mock local provider servers and clean temp dirs are configured
    When record_corpus.sh captures reference outputs and manifest hashes
    Then all fixtures replay deterministically with matching hashes

  @P0 @happy
  Scenario: TUI, extension and negative fixtures recorded
    Given fixed terminal size, scripted keys and extension corpus are available
    When the recorder captures raw frames and negative error outputs
    Then all golden frames, error classes and invariants are stored with their manifest revision

