Feature: Implement extended providers: Bedrock, Azure, Vertex and model catalog/discovery

  @P0 @bad
  Scenario: Cloud auth/endpoint/stream mismatch
    Given recorded Bedrock/Azure/Vertex fixtures exercise signing/auth, endpoint paths, streaming and errors
    When the cloud provider check runs
    Then it exits 2 and names the mismatched request/event/error
    And invariant: protocol-specific auth, endpoints and streams match wire fixtures

  @P0 @bad
  Scenario: Shortcut rejected during bedrock, azure and vertex wire transports
    Given cloud providers are faked by routing them through the OpenAI transport
    When the bedrock, azure and vertex wire transports check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @bad
  Scenario: Missing or stale catalog yields wrong fallback
    Given catalog fixtures include unknown models, custom base URLs and virtual model mapping
    When the catalog check runs
    Then it exits 2 on wrong model resolution, fallback or catalog output
    And invariant: model resolution and discovery match reference including failures

  @P0 @bad
  Scenario: Shortcut rejected during model catalog, discovery, custom and virtual models
    Given cloud providers are faked by routing them through the OpenAI transport
    When the model catalog, discovery, custom and virtual models check runs
    Then the gate exits 2 and reports the forbidden shortcut
    And invariant: the real path produces the observable result without shortcuts

  @P0 @happy
  Scenario: Cloud provider fixtures pass
    Given recorded wire fixtures and local mock servers exist
    When Blood sends/consumes each fixture
    Then normalized requests, event streams and errors match the oracle

  @P0 @happy
  Scenario: Model catalog and custom/virtual resolution match
    Given catalog/discovery fixtures and custom model configs exist
    When Blood resolves and lists models for the fixtures
    Then resolved models, discovery output and diagnostics match the oracle

