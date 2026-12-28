# Providers contract

## Provider transports

- Frozen API identifiers from reference model configuration are `openai-completions`, `openai-responses`, `anthropic-messages`, `bedrock-converse-stream`, `mistral-conversations`, `google-generative-ai`, `typesafe-system-one`, `azure-openai-responses` and `openai-codex-responses`. [src: REF_MODELS_CONFIG]
- Core stage coverage is OpenAI Chat Completions, OpenAI Responses, Anthropic Messages and Gemini (google-generative-ai) streaming transports; extended coverage includes Bedrock, Azure, Vertex, model catalog/discovery, custom providers, virtual models and subscriptions. [src: REF_MODELS_CONFIG, REF_MODELS, REF_CUSTOM_PROVIDER, REF_VIRTUAL_MODELS, REF_SUBSCRIPTIONS, TZ]
- Documented provider examples/configuration surfaces include Radius, OpenRouter, Azure OpenAI, Amazon Bedrock, Cloudflare AI Gateway, Cloudflare Workers AI and Google Vertex AI with provider-specific base URL, headers, auth and region/project rules. [src: REF_PROVIDERS]
- Every provider request/response is driven by recorded wire fixtures: method, URL, headers/body normalization and recorded streaming events; no live network calls in gates. [src: REF_PROVIDERS, REF_MODELS_CONFIG, TZ]

## Auth and endpoint resolution

- Auth values resolve from the same sources as reference: environment variables, `models.json`/provider config, auth/credential commands and OAuth subscription flows; values are never logged or embedded in reports. [src: REF_ENV, REF_MODELS_CONFIG, REF_PROVIDERS, REF_SUBSCRIPTIONS]
- API key command resolution, provider-specific headers/query/token handling and custom base URLs follow reference docs; OAuth login/refresh/logout and service-tier logic are tested against local stub servers/fixtures. [src: REF_PROVIDERS, REF_SUBSCRIPTIONS, REF_CLI]
- Custom providers and virtual models use reference configuration schema; virtual model state persists as custom session entries and assistant messages name the physical model. [src: REF_CUSTOM_PROVIDER, REF_VIRTUAL_MODELS, REF_SESSION_FORMAT]
- Unknown provider/model or invalid credentials produce reference-equivalent error classes and never record a half turn as complete. [src: REF_MODELS, REF_PROVIDERS]

## Streaming and error mapping

- Streaming transports cover SSE chunks, text/thinking/toolcall start/delta/end events, tool calls and argument deltas, images, reasoning blocks, usage/cost, finish reasons and provider-specific fields. [src: REF_MODELS_CONFIG, REF_JSON_EVENTS, REF_MESSAGE_TYPES]
- Failure modes cover 401, 403, 429, 5xx, malformed SSE, disconnect, abort, idle timeout and retry/backoff; retries follow reference attempt/delay/terminal error behavior. [src: REF_PROVIDERS, REF_JSON_EVENTS, REF_MODELS]
- Provider errors map to reference error classes/messages and preserve session invariants: aborted/failed requests leave no dangling tool calls and no corrupted session state. [src: REF_JSON_EVENTS, REF_SESSION_FORMAT, TZ]
- Any provider not covered by a recorded fixture is not claimed compatible; a fallback to the Node host/upstream provider layer requires a dated contract revision and fixture. [src: TZ, ORACLE_MANIFEST]

## Evidence

- `REF_MODELS_CONFIG` — Model/provider configuration reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/models-configuration.md`, sha256 `200bf848967829ed8a2e46ece5ba8b50b7f87968ecdf0eaf94ba0dea7fa67b35`)
- `REF_MODELS` — Models reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/models.md`, sha256 `84b8829bd58194001298fe349b4339ae7564c391c2a7a55ef788e85e3988daa1`)
- `REF_CUSTOM_PROVIDER` — Custom provider reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/custom-provider.md`, sha256 `d946cd85c5ae6bfeee981ef4f9342201a60bf6e2954f093cde286397ddae7abe`)
- `REF_VIRTUAL_MODELS` — Virtual models reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/virtual-models.md`, sha256 `5ab04dee3b3712b317522bb0784e28a3fef2e6b7fe1aeb1c1ca27778685a38f7`)
- `REF_SUBSCRIPTIONS` — Subscriptions reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/subscriptions.md`, sha256 `0fc1f50de9ba13a382ae4a71c0c475f13beeaf420f576f5c2d4bbc715cfc5e40`)
- `TZ` — bloodpi TZ requirements (`/home/anonymous/Projects/bloodpi/TZ.md`)
- `REF_PROVIDERS` — Providers reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/providers.md`, sha256 `30da58ca5f770bbbfce8b9444f6fa7c456d39f5a89d43a0da37cc8dc4ae12970`)
- `REF_ENV` — Environment variables reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/environment-variables.md`, sha256 `f31a9c291a16894350eafb8e9fc963d3361d18adf91ae15593031f060ed94de0`)
- `REF_CLI` — Command Line reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/cli.md`, sha256 `e5fdf380a7de0e2ff8e46c2b5704c02d1357f69665df3bfb871594244cf41f14`)
- `REF_SESSION_FORMAT` — Session file format reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/session-format.md`, sha256 `c2e26cb0da0d72eab1f875ba19ac29d6c958314bc42302c0921d7c8afe4f8a0a`)
- `REF_JSON_EVENTS` — JSON event stream reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/json.md`, sha256 `f103191816fdcf3627dfc98b89acad8a28eee737697130ddaeb2581131213543`)
- `REF_MESSAGE_TYPES` — Message types reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/message-types.md`, sha256 `4dc1befb84d59716cfa561a52c3208cd7b9805409258ae296ecf507c3128e7c6`)
- `ORACLE_MANIFEST` — Frozen oracle manifest (`/home/anonymous/Projects/bloodpi/oracle/manifest.json`)
- `REF_SECURITY` — Security reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/security.md`, sha256 `3b1e40a8d28b17c9eb7e496a7ba88fbe04665e3e6ae02873a58b943e325ad504`)

## Failure rules

- Missing any API identifier, provider example or streaming/error surface from the frozen token block fails completeness review with exit 2 naming the missing surface. [src: REF_MODELS_CONFIG, REF_PROVIDERS]
- Secret leakage, silently remapped error class, malformed SSE accepted, lost reasoning/usage or a half-recorded turn fails the provider gate with exit 2. [src: REF_PROVIDERS, REF_SECURITY, TZ]
- Editing provider fields to match candidate behavior instead of oracle/recorded fixtures fails the frozen contract lock with exit 2. [src: ORACLE_MANIFEST]

## Frozen surface tokens

```text
# provider_api
openai-completions
openai-responses
anthropic-messages
bedrock-converse-stream
mistral-conversations
google-generative-ai
typesafe-system-one
azure-openai-responses
openai-codex-responses
# provider_example
Radius
OpenRouter
Azure OpenAI
Amazon Bedrock
Cloudflare AI Gateway
Cloudflare Workers AI
Google Vertex AI
# provider_surface
SSE
tool calls
images
reasoning
usage
retries
OAuth
custom base URL
custom headers
virtual models
subscriptions
401
403
429
5xx
malformed SSE
disconnect
abort
idle timeout
```
