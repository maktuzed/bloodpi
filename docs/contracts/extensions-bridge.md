# Extensions bridge contract

## Boundary

- Blood core owns session, agent, config and event state; the unmodified Node runtime hosts upstream TypeScript extensions and npm dependencies, with no forked extension API semantics. [src: REF_EXTENSIONS, TZ]
- Communication is a local authenticated channel (stdio or Unix socket) using newline-framed JSON-RPC-style messages; it is not exposed on TCP and rejects unauthenticated peers. [src: TZ, REF_EXTENSIONS]
- The host loads unmodified packages from `~/.pi` and settings packages including pi-kit; it never writes session or config files directly and core flushes all canonical state atomically. [src: REF_PACKAGES, REF_SETTINGS, TZ]
- Extension-provided tools, commands, providers, resources and custom UI return through the bridge into Blood core; observable behavior matches the reference stream. [src: REF_EXTENSIONS, REF_RPC_UI]

## Covered surface

- Frozen `ExtensionAPI` and context methods are every token in `extension_api`: lifecycle registration, tools, messages, entries, labels, commands, renderers, markdown transformers, shortcuts, flags, exec, tool sets, namespaces, models, thinking, events, providers, virtual models, MCP registration, tool renderers and settings. [src: REF_EXTENSIONS]
- Frozen hook/event names are every token in `extension_event`, spanning startup/resources/session/agent/model/tool/user-bash/input/provider hooks with reference ordering, composition and cancellation/veto semantics. [src: REF_EXTENSIONS]
- Custom extension TUI components render through the structured bridge and `rpc-extension-ui` records, preserving select/confirm/input/editor/notify/status/widget/title/editor-text behavior and modal cleanup. [src: REF_EXTENSIONS, REF_RPC_UI, REF_TUI]
- MCP support runs unmodified upstream client behavior with exposures `codemode`, `codemode-deferred`, `deferred`, `direct` and `hidden`; codemode runs QuickJS-WASI upstream with reference tool namespace/error behavior. [src: REF_MCP, REF_CODEMODE]
- Packages, skills, prompt templates, themes, context files and settings discovery match reference locations/manifests and load without source edits or monkey-patching. [src: REF_PACKAGES, REF_SKILLS, REF_PROMPT_TEMPLATES, REF_THEMES, REF_SETTINGS]
- Extension tools/commands/providers are registered through the same API names (`registerTool`, `registerCommand`, `registerProvider`, custom UI, MCP, codemode, packages, skills, prompt templates, themes) and appear identically in CLI/RPC/session/TUI surfaces. [src: REF_EXTENSIONS]

## Failure isolation and lifecycle

- Host spawns lazily only when extensions, packages, MCP or codemode are active; pure-core mode never starts Node. [src: TZ, REF_EXTENSIONS]
- Host crash, hang or timeout is detected, surfaced with reference-equivalent diagnostics and never corrupts session files; core stays usable and restarts the host per policy. [src: REF_EXTENSIONS, TZ]
- Shutdown closes the channel, terminates child processes and leaves no orphans; descriptors/threads/memory are bounded and measured. [src: TZ, REF_EXTENSIONS]
- Extension failures (missing package, invalid config, hook throw, provider error, MCP disconnect) produce reference-equivalent diagnostics and isolation without partial writes. [src: REF_EXTENSIONS, REF_MCP, TZ]

## Evidence

- `REF_EXTENSIONS` — Extensions API reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/extensions.md`, sha256 `611331e6c7f5adb5844d9962d9ba25d5e0aad7dac3208954b661a085c189cda9`)
- `TZ` — bloodpi TZ requirements (`/home/anonymous/Projects/bloodpi/TZ.md`)
- `REF_PACKAGES` — Packages reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/packages.md`, sha256 `f03ce96224985c1b0daac643cb6edc97a58701c492243c8eda16a7d1633e9dac`)
- `REF_SETTINGS` — Settings reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/settings.md`, sha256 `4f207f2af61f6d905cf8e29d5e8b5225a54ff9fd40e9e839f2bef6491cd7d971`)
- `REF_RPC_UI` — RPC extension UI reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/rpc-extension-ui.md`, sha256 `3c6f2c6edfc8b1ace6642343727aef97a7e9234c85509850921b52d6ff09a48e`)
- `REF_TUI` — TUI extension/component reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/tui.md`, sha256 `5fecd255d262bb2bb0746f0256c36aa6bdf686f8832bc2e7df180b78bb3f8181`)
- `REF_MCP` — MCP reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/mcp.md`, sha256 `5c5c8b16c86712d7da73734e01b2c3de545ccda50424d4b860134c3f97eca748`)
- `REF_CODEMODE` — Codemode reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/codemode.md`, sha256 `ffd8b93467de58c3910fa7f72876ccce2216e3d909efb8e4c3d34fb4b022d1a1`)
- `REF_SKILLS` — Skills reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/skills.md`, sha256 `33ec6c9d030d08e738d94a5273bf0f2f0bee3f6d7cfb776b356a14c0dd04d89f`)
- `REF_PROMPT_TEMPLATES` — Prompt templates reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/prompt-templates.md`, sha256 `3ca3033678cd7f762d8bf4fff40e52e6c7fce3e5c6f24716105fa7fcbca60267`)
- `REF_THEMES` — Themes reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/themes.md`, sha256 `6f11eb43ca6dad4c71bcfa2fc72ac13c013e3cb9383688b88923e0139b2d097c`)
- `REF_SECURITY` — Security reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/security.md`, sha256 `3b1e40a8d28b17c9eb7e496a7ba88fbe04665e3e6ae02873a58b943e325ad504`)
- `ORACLE_MANIFEST` — Frozen oracle manifest (`/home/anonymous/Projects/bloodpi/oracle/manifest.json`)

## Failure rules

- Missing any API method, event, exposure mode or capability token from the frozen token blocks fails review with exit 2 naming the missing surface. [src: REF_EXTENSIONS, REF_MCP]
- Unauthenticated IPC, Node spawn in pure-core mode, orphan host/child processes or session corruption from host failure fails the bridge gate with exit 2. [src: TZ, REF_SECURITY]
- Any extension requiring source edits or a forked API contract blocks acceptance; contract edits to match candidate behavior fail the frozen contract lock with exit 2. [src: REF_EXTENSIONS, ORACLE_MANIFEST]

## Frozen surface tokens

```text
# extension_api
ctx.ui
ctx.mode
ctx.hasUI
ctx.cwd
ctx.isProjectTrusted
ctx.sessionManager
ctx.modelRegistry
ctx.model
ctx.thinkingLevel
ctx.scopedModels
ctx.signal
ctx.isIdle
ctx.abort
ctx.hasPendingMessages
ctx.shutdown
ctx.getContextUsage
ctx.compact
ctx.getSystemPrompt
ctx.getSystemPromptOptions
ctx.waitForIdle
ctx.newSession
ctx.fork
ctx.navigateTree
ctx.switchSession
ctx.reload
pi.on
pi.registerTool
pi.sendMessage
pi.sendUserMessage
pi.appendEntry
pi.appendUsage
pi.setSessionName
pi.getSessionName
pi.setLabel
pi.registerCommand
pi.getCommands
pi.registerMessageRenderer
pi.registerMarkdownTransformer
pi.registerEntryRenderer
pi.registerShortcut
pi.registerFlag
pi.exec
pi.getActiveTools
pi.getAllTools
pi.setActiveTools
pi.registerPendingNamespace
pi.getPendingNamespaces
pi.setModel
pi.getThinkingLevel
pi.setThinkingLevel
pi.events
pi.registerProvider
pi.unregisterProvider
pi.registerVirtualModel
pi.unregisterVirtualModel
pi.registerMcpServer
pi.unregisterMcpServer
pi.getMcpServers
pi.registerToolRenderer
pi.getSettings
# extension_event
project_trust
resources_discover
mcp_servers_change
session_start
session_info_changed
session_before_switch
session_before_fork
session_before_compact
session_compact
session_compact_failed
session_before_tree
session_tree
session_shutdown
before_agent_start
agent_start
agent_end
agent_before_settle
agent_settled
ui_prompt_start
ui_prompt_end
turn_start
turn_end
message_start
message_update
message_end
tool_execution_start
tool_execution_update
tool_execution_end
context
context_with_system
before_provider_headers
before_provider_request
after_provider_response
provider_stream_event
cache_warming_decision
model_select
thinking_level_select
tool_call
tool_result
user_bash
input
# mcp_exposure
codemode
codemode-deferred
deferred
direct
hidden
# extension_capability
registerTool
registerCommand
registerProvider
custom UI
MCP
codemode
packages
skills
prompt templates
themes
```
