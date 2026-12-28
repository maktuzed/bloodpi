---
id: "33"
title: "Implement extended providers: Bedrock, Azure, Vertex and model catalog/discovery"
priority: P0
status: pending
depends_on: ["G32"]
gate_out: G33
tz: ["§3 FR-08, FR-09; §4 NFR-01, NFR-02, NFR-06"]
scenarios: ["scenarios/33-providers-extended.feature"]
contracts: ["docs/contracts/providers.md", "docs/contracts/security.md"]
files: ["src/providers/bedrock.blood", "src/providers/azure.blood", "src/providers/vertex.blood", "src/core/model_catalog.blood", "tests/providers/cloud/"]
---

# 33 — Implement extended providers: Bedrock, Azure, Vertex and model catalog/discovery

## Outcome

Bedrock, Azure and Vertex transports, model catalog/discovery and custom/virtual model selection match recorded reference wire fixtures and error behavior.

## Subtasks

### 33.1 Bedrock, Azure and Vertex wire transports

- **Bad path -- Cloud auth/endpoint/stream mismatch.** Given recorded Bedrock/Azure/Vertex fixtures exercise signing/auth, endpoint paths, streaming and errors, when the cloud provider check runs, then it exits 2 and names the mismatched request/event/error; invariant: protocol-specific auth, endpoints and streams match wire fixtures. `[TZ.md §3 FR-08, FR-09; §4 NFR-01, NFR-02, NFR-06]`
- **Bad path -- Shortcut rejected.** Given cloud providers are faked by routing them through the OpenAI transport, when the bedrock, azure and vertex wire transports check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-08, FR-09; §4 NFR-01, NFR-02, NFR-06]`
- **Happy path -- Cloud provider fixtures pass.** Given recorded wire fixtures and local mock servers exist, when Blood sends/consumes each fixture, then normalized requests, event streams and errors match the oracle. `[TZ.md §3 FR-08, FR-09; §4 NFR-01, NFR-02, NFR-06]`

### 33.2 Model catalog, discovery, custom and virtual models

- **Bad path -- Missing or stale catalog yields wrong fallback.** Given catalog fixtures include unknown models, custom base URLs and virtual model mapping, when the catalog check runs, then it exits 2 on wrong model resolution, fallback or catalog output; invariant: model resolution and discovery match reference including failures. `[TZ.md §3 FR-08, FR-09; §4 NFR-01, NFR-02, NFR-06]`
- **Bad path -- Shortcut rejected.** Given cloud providers are faked by routing them through the OpenAI transport, when the model catalog, discovery, custom and virtual models check runs, then the gate exits 2 and reports the forbidden shortcut; invariant: the real path produces the observable result without shortcuts. `[TZ.md §3 FR-08, FR-09; §4 NFR-01, NFR-02, NFR-06]`
- **Happy path -- Model catalog and custom/virtual resolution match.** Given catalog/discovery fixtures and custom model configs exist, when Blood resolves and lists models for the fixtures, then resolved models, discovery output and diagnostics match the oracle. `[TZ.md §3 FR-08, FR-09; §4 NFR-01, NFR-02, NFR-06]`

## Exit gate

Gate G33 opens when every scenario in `scenarios/33-providers-extended.feature` passes, the task's bad paths fail before the fix, two clean passes and an independent accepted review are recorded, and the stage/MVP evidence is captured. Failure blocks every descendant task.

## Verification evidence

Pending (task not started).
