Feature: Implement packages and resources: git/npm install, settings packages, skills, prompts, themes and AGENTS

  @P0 @bad
  Scenario: Offline package fixture leaves partial state or wrong error
    Given a local git/npm package fixture is missing a dependency, fails install or loads from settings
    When the package check runs
    Then it exits 2 on partial config state, modified user files or wrong error
    And invariant: failed package operations leave config and package directories unchanged

  @P0 @bad
  Scenario: Shortcut rejected during package install/load and settings packages
    Given packages are manually copied or whitelisted instead of going through the package pipeline
    When the package install/load and settings packages check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Broken resource crashes or edits user files
    Given a broken skill/prompt/theme/AGENTS file or missing directory is encountered
    When the resources parity check runs
    Then it exits 2 on crash, silent skip, wrong precedence or user-file mutation
    And invariant: discovery is read-only and matches reference precedence/errors

  @P0 @bad
  Scenario: Shortcut rejected during resources discovery, skills, prompts, themes and agents context
    Given packages are manually copied or whitelisted instead of going through the package pipeline
    When the resources discovery, skills, prompts, themes and agents context check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Packages install and load from fixtures
    Given offline git/npm package fixtures and settings package manifests exist
    When Blood installs/loads packages and compares resource lists
    Then package state, loaded resources and diagnostics match the oracle

  @P0 @happy
  Scenario: Resources, skills, prompts, themes and context match
    Given shared pi resource fixtures with valid and broken files exist
    When Blood discovers and renders resources
    Then discovered lists, rendered context and diagnostics match the oracle

