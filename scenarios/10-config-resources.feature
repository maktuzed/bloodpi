Feature: Implement settings, models, credentials, skills, prompts, themes and context loading

  @P0 @bad
  Scenario: Invalid config or credential leaks secret
    Given settings/models contain invalid JSON or a canary secret appears in an error
    When the config parity check runs
    Then it exits 2 with the reference error class and redacts the canary
    And invariant: config errors are safe and match reference precedence

  @P0 @bad
  Scenario: Shortcut rejected during settings, models and credentials resolution parity
    Given default model lists or resource paths are hardcoded instead of loaded from the shared pi layout
    When the settings, models and credentials resolution parity check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Broken resource path crashes or is skipped silently
    Given a missing or unreadable resource directory or file exists
    When the resources check runs
    Then it exits 2 and returns the reference diagnostic
    And invariant: resource discovery is deterministic and never mutates user files

  @P0 @bad
  Scenario: Shortcut rejected during skills, prompt templates, themes and project context discovery
    Given default model lists or resource paths are hardcoded instead of loaded from the shared pi layout
    When the skills, prompt templates, themes and project context discovery check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Settings, models and credentials resolve like reference
    Given layered global/project/env fixtures with known precedence exist
    When Blood resolves effective settings, models and credentials
    Then the resolved view and diagnostics match the oracle

  @P0 @happy
  Scenario: Resources and context discovered unchanged
    Given shared pi skill/prompt/theme/AGENTS fixtures exist
    When Blood discovers resources for the fixture project
    Then the discovered list, precedence and rendered context match the oracle

