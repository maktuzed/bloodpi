Feature: Implement layouts, sidebar/sessions, overlays, settings panels and themes

  @P0 @bad
  Scenario: Narrow resize overlaps or clips content
    Given the terminal is resized across narrow and wide breakpoints with a populated session list
    When the layout golden check runs
    Then it exits 2 and names the first overlapping/clipped cell
    And invariant: layouts remain valid at every supported width and never corrupt state

  @P0 @bad
  Scenario: Shortcut rejected during sidebar, session list and resize layout
    Given the layout is hardcoded to one terminal size
    When the sidebar, session list and resize layout check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Overlay cancel leaves stale screen or wrong setting
    Given an overlay is opened, navigated, cancelled or confirms a setting/model change
    When the overlay state check runs
    Then it exits 2 if the screen is stale or the persisted setting differs from reference
    And invariant: overlay transitions are reversible and settings changes match reference

  @P0 @bad
  Scenario: Shortcut rejected during overlays, settings/models panels and themes
    Given the layout is hardcoded to one terminal size
    When the overlays, settings/models panels and themes check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Layouts and sidebar match at all sizes
    Given golden layouts at multiple terminal sizes exist
    When Blood renders the layout at each size
    Then all frames match golden cells and resize state is preserved

  @P0 @happy
  Scenario: Overlays, settings panels and themes match
    Given scripted panel interactions and setting fixtures exist
    When Blood drives the panels and compares frames/state
    Then frame sequence, selected values and persisted changes match the oracle

