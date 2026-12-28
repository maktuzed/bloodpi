# Providers contract

- Provider transports are driven by recorded wire fixtures: request method/URL/headers/body normalization and recorded streaming response events.
- Core coverage: OpenAI Chat Completions, OpenAI Responses, Anthropic Messages and Gemini; extended coverage: Bedrock, Azure, Vertex, catalog/discovery, custom providers and virtual models.
- Fixtures cover streaming SSE chunks, tool calls and arguments deltas, images, reasoning/thinking blocks, usage/cost fields, finish reasons, malformed SSE, disconnect, abort, idle timeout, 401/403/429/5xx, retries/backoff and custom base URLs/headers.
- Auth values are resolved from the same settings/env/credential sources as reference and are never logged; OAuth login/refresh/logout flows are tested against local stub servers/fixtures.
- Provider errors map to reference error classes/messages and preserve session invariants (no half turn recorded as complete).
- Any provider not yet covered by a fixture is not claimed compatible; the fallback is the Node host/upstream provider layer only if compatibility requires it, recorded as a dated contract revision.
