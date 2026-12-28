# Security contract

## Security boundaries

- Model-generated commands/code are untrusted; Pi has account permissions and does not ask approval before every tool call; safety comes from limiting accessible files/credentials/processes/network. [src: REF_SECURITY]
- Project trust protects `.pi/settings.json`, `.pi/mcp.json`, `.pi/extensions`, `.pi/skills`, `.pi/prompts`, `.pi/themes`, `.pi/SYSTEM.md`, `.pi/APPEND_SYSTEM.md` and `.agents/skills`; context files `AGENTS.override.md`, `AGENTS.md`, `CLAUDE.md` load regardless unless disabled. [src: REF_SECURITY]
- Trust decision precedence is `--approve`/`--no-approve`, extension `project_trust`, saved decision in `~/.pi/agent/trust.json` (closest parent), then `defaultProjectTrust` values `ask` (default), `always`, `never`. [src: REF_SECURITY]
- Print/JSON/RPC modes cannot prompt; `always` loads protected resources, `ask`/`never` skip them; `sessionDir` lookup occurs before trust resolution as documented. [src: REF_SECURITY]

## Credential and redaction rules

- Credentials/tokens/API keys resolve only from reference-compatible sources and never appear in logs, telemetry, session files (except reference provider metadata without secrets), judge reports, error output or test artifacts. [src: REF_SECURITY, REF_ENV, TZ]
- Redaction covers headers, query parameters, auth URLs and tool output; a planted canary secret fixture must never appear in candidate output/reports. [src: REF_SECURITY, TZ]
- `pi auth print-api-key` and `pi auth print-bearer-token` are explicit output channels with reference command semantics; other commands must not echo secrets. [src: REF_CLI]
- Environment variables follow reference names/precedence; secrets are not printed in `--help` (only variable names appear) or diagnostics. [src: CLI_HELP, REF_ENV]

## Local IPC and project trust

- Local compatibility-host IPC uses an authenticated channel (random token/peer checks) over stdio or loopback Unix socket only; no unauthenticated network listener exists. [src: TZ, REF_EXTENSIONS]
- Extension host subprocesses inherit sanitized environment, run unmodified packages and are terminated on shutdown/timeout with no orphan processes. [src: TZ, REF_EXTENSIONS]
- Shell/tool execution safety, refusal/error behavior and path traversal/absolute-path semantics match reference; no implicit sandbox is claimed beyond reference behavior. [src: REF_SECURITY, REF_TOOL_PATH, TZ]
- Bench/judge gates perform no network calls; live-provider checks are opt-in and never part of deterministic gates. [src: TZ, REF_SECURITY]

## Evidence

- `REF_SECURITY` — Security reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/security.md`, sha256 `3b1e40a8d28b17c9eb7e496a7ba88fbe04665e3e6ae02873a58b943e325ad504`)
- `REF_ENV` — Environment variables reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/environment-variables.md`, sha256 `f31a9c291a16894350eafb8e9fc963d3361d18adf91ae15593031f060ed94de0`)
- `TZ` — bloodpi TZ requirements (`/home/anonymous/Projects/bloodpi/TZ.md`)
- `REF_CLI` — Command Line reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/cli.md`, sha256 `e5fdf380a7de0e2ff8e46c2b5704c02d1357f69665df3bfb871594244cf41f14`)
- `CLI_HELP` — Captured reference pi 1.12.0 --help stdout (`/home/anonymous/Projects/bloodpi/docs/contracts/reference/cli-help.txt`, sha256 `a65d16908686f828362c079524559d84f99e3240a6846461aac1eaa16dc7e88a`)
- `REF_EXTENSIONS` — Extensions API reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/extensions.md`, sha256 `611331e6c7f5adb5844d9962d9ba25d5e0aad7dac3208954b661a085c189cda9`)
- `REF_TOOL_PATH` — Tool path resolution source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/path-utils.js`, sha256 `75d55797a544df10f27e18a7ec9abcc54df0f6a317b6810b2c22e224cb2c3088`)
- `ORACLE_MANIFEST` — Frozen oracle manifest (`/home/anonymous/Projects/bloodpi/oracle/manifest.json`)

## Failure rules

- Missing any project-trust resource or trust rule token from the frozen token blocks fails completeness review with exit 2 naming the missing surface. [src: REF_SECURITY]
- Any secret leak (canary or credential), unauthenticated IPC listener, orphan host/child or gate network call fails the security gate with exit 2. [src: REF_SECURITY, TZ]
- Editing security/trust rules to match candidate behavior instead of reference fails the frozen contract lock with exit 2. [src: REF_SECURITY, ORACLE_MANIFEST]

## Frozen surface tokens

```text
# project_trust_resource
.pi/settings.json
.pi/mcp.json
.pi/extensions
.pi/skills
.pi/prompts
.pi/themes
.pi/SYSTEM.md
.pi/APPEND_SYSTEM.md
.agents/skills
# trust_rule
trust.json
defaultProjectTrust
ask
always
never
--approve
--no-approve
```
