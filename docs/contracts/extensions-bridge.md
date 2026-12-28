# Extensions bridge contract

## Boundary

- Blood core is the single owner of session/agent state. The Node compatibility host loads the unmodified upstream TypeScript extension API and npm dependencies.
- Communication is a local authenticated channel (stdio/Unix socket) with newline-framed JSON-RPC style messages; it is not exposed on TCP.
- The host must run unmodified packages from `~/.pi`/settings packages including pi-kit; no source rewriting, monkey-patching of extension semantics or forked API contract is allowed.

## Covered surface

- Lifecycle/hooks/events, `registerTool`, `registerCommand`, `registerProvider`, `ctx` APIs, session/model/ui/status calls, resources discovery, skills/prompt templates/themes, package install/load.
- Custom extension TUI components are rendered through a structured bridge that preserves observable terminal output and input behavior; `rpc-extension-ui` commands/events match reference.
- Extension-provided model providers flow through Blood core provider/agent loop with reference-identical events.
- MCP clients and codemode QuickJS-WASI run unmodified in the host when active.

## Failure isolation and lifecycle

- Host is spawned lazily only when extensions/packages/MCP/codemode are active; pure core mode never starts Node.
- Host crash/hang/timeout is detected, surfaced with reference-equivalent diagnostics, and does not corrupt session files; core remains usable and can restart the host per policy.
- Shutdown closes the channel, terminates child processes and leaves no orphans; resource usage is bounded and measured.
