# CLI contract

## Frozen CLI surface

- Frozen from reference `pi 1.12.0` `--help`, `docs/cli.md` and `docs/cli-integration.md`; the captured help transcript is the authoritative flag/alias and environment-variable list. [src: CLI_HELP, REF_CLI, REF_CLI_INTEGRATION]
- Positional arguments: initial prompt messages, `@path` text/image attachments, and `--` to end option parsing so prompts may begin with `-`; `--help`/`-h` and `--version`/`-v` print to stdout and exit 0. [src: CLI_HELP, REF_CLI]
- Option surface includes every flag and alias in the frozen token block, including model/provider, thinking, models cycling, tools, resources, prompts, session selectors, TUI mode, approval, offline, export and version/help flags. [src: CLI_HELP, REF_CLI]
- Package and maintenance subcommands are `pi install`, `pi remove`, `pi uninstall`, `pi update`, `pi list`, `pi config`, `pi auth` and `pi mcp`; update targets/aliases include `--self`, `self`, `pi`, `--extensions`, `--models`, `--all`, and `--extension`; `pi uninstall` aliases `pi remove`. [src: REF_CLI]
- Credential subcommands are `pi auth login`, `pi auth logout`, `pi auth check`, `pi auth print-api-key` and `pi auth print-bearer-token`; `auth check` exits 0/1/2 for ready/not_ready/invalid and `--json`/`--credentials`/`--no-refresh`/`--min-expiry` are documented options. [src: REF_CLI]
- MCP subcommands are `pi mcp add`, `pi mcp remove`, `pi mcp list`, `pi mcp login` and `pi mcp logout`, with `-l`/`--local`, `--json`, `--env`, `--cwd`, `--url`, `--header`, `--bearer-token-env-var`, OAuth client flags, `--timeout`, `--exposure` and `--description` as documented. [src: REF_CLI, REF_MCP]
- Built-in tool names include `read`, `bash`, `powershell`, `edit`, `write`, `grep`, `find`, `ls`, plus `codemode` and `tool_search`; `--no-tools`, `--no-builtin-tools`, `--tools`/`-t` and `--exclude-tools`/`-xt` control the effective allow/deny sets and `+name`/`-name` deltas. [src: CLI_HELP, REF_CLI, REF_MCP]
- Thinking levels are exactly `off`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max`; model patterns accept `provider/id`, fuzzy/glob matching and optional `:<thinking>` suffix. [src: CLI_HELP, REF_CLI]
- Output modes are `text` (default), `json` (JSONL events) and `rpc` (persistent JSONL protocol); `--print`/`-p` runs prompts then exits; `--tui-mode` selects `fullscreen` or `regular`. [src: CLI_HELP, REF_CLI, REF_RPC]
- All reference environment variables listed in the frozen token block are recognized; `PI_CODING_AGENT_DIR`, `PI_CODING_AGENT_SESSION_DIR`, `PI_PACKAGE_DIR`, `PI_OFFLINE` and `PI_SELF_UPDATE_COMMAND` retain documented precedence and effects. [src: CLI_HELP, REF_ENV, REF_CLI]

## Modes and exit classes

- Exit 0 is success, including `pi auth check` ready and `pi mcp list` when all enabled servers connect; exit 1 is command-defined failure such as `pi mcp list` invalid/disconnected server, `pi auth check` not_ready, and observed CLI usage/config failures such as unknown options, conflicting `--session-id`/`--continue`, and unknown providers; exit 2 is `pi auth check` invalid and the gate/contract check scripts, not a universal CLI usage exit code. [src: REF_CLI, REF_MCP, ORACLE_MANIFEST]
- Dated oracle revision 2026-12-28 (corpus revision `bloodpi-corpus-1`): negative fixtures `negative/unknown-flag`, `negative/session-id-conflict` and `negative/unknown-provider` observed exit 1 with the `Error:` diagnostic on stderr and no session file created; the earlier summary that assigned usage/config failures to exit 2 is superseded by these reference observations. [src: ORACLE_MANIFEST, REF_CLI]
- Unknown flags, missing flag values and conflicting selectors fail before opening/creating a session file and print the diagnostic on stderr; help and version output go to stdout, protocol mode keeps stdout protocol-only. [src: CLI_HELP, REF_CLI, REF_RPC]
- Forbidden selector combinations include `--fork` with `--session`/`--continue`/`--resume`/`--no-session`, and `--session-id` with `--session`/`--continue`/`--resume` (except `--fork` to choose the new session id). [src: REF_CLI]
- Print/JSON/RPC modes cannot show the interactive project-trust prompt; without an override, extension decision or saved trust, `defaultProjectTrust` `always` loads protected project resources while `ask`/`never` skip them. [src: REF_SECURITY]
- RPC mode rejects `@file` prompt arguments and requires prompts through the `prompt` command; RPC errors are structured responses, not process crashes. [src: REF_RPC]
- Credential values never appear in diagnostics, `--help` or error output; `pi auth print-api-key` and `pi auth print-bearer-token` are the explicit output channels and must behave as documented. [src: REF_CLI, REF_SECURITY]

## Configuration precedence

- Reference discovery reads user config under `~/.pi/agent` (or `--agent-dir`/`PI_CODING_AGENT_DIR`), session storage under the session directory override or `PI_CODING_AGENT_SESSION_DIR` or setting default, and project resources under `.pi` only when project trust permits. [src: REF_SETTINGS, REF_CONFIGURATION, REF_SECURITY]
- Project trust applies first from `--approve`/`--no-approve`, then an extension `project_trust` decision, then saved decision in `~/.pi/agent/trust.json` (closest parent), then `defaultProjectTrust` (`ask` default; `always`/`never` only). [src: REF_SECURITY]
- Context files `AGENTS.override.md`, `AGENTS.md` and `CLAUDE.md` load regardless of project trust unless context loading is disabled; skills, prompt templates, themes, packages and settings follow reference discovery and trust rules. [src: REF_SECURITY, REF_SETTINGS, REF_SKILLS, REF_PROMPT_TEMPLATES, REF_THEMES]
- Resolution precedence follows reference docs and fixtures: command-line flags override environment variables, which override trusted project settings, which override user settings, which override defaults; when a reference observation conflicts with a summary, the recorded oracle fixture wins and the contract gets a dated revision. [src: REF_SETTINGS, REF_CONFIGURATION, REF_ENV, TZ]
- Missing or invalid config/credential reports the reference error class/message shape, never leaks secret values, and does not write partial settings or session state. [src: REF_CONFIGURATION, REF_SECURITY, TZ]

## Evidence

- `CLI_HELP` — Captured reference pi 1.12.0 --help stdout (`/home/anonymous/Projects/bloodpi/docs/contracts/reference/cli-help.txt`, sha256 `a65d16908686f828362c079524559d84f99e3240a6846461aac1eaa16dc7e88a`)
- `REF_CLI` — Command Line reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/cli.md`, sha256 `e5fdf380a7de0e2ff8e46c2b5704c02d1357f69665df3bfb871594244cf41f14`)
- `REF_CLI_INTEGRATION` — CLI integration reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/cli-integration.md`, sha256 `edf8e723a70b4c3c40275db0391219e55d30597936212a9cfdef33963dd37f93`)
- `REF_MCP` — MCP reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/mcp.md`, sha256 `5c5c8b16c86712d7da73734e01b2c3de545ccda50424d4b860134c3f97eca748`)
- `REF_RPC` — RPC mode reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/rpc.md`, sha256 `54e29df00e080c962df4fbb516dc441a9ce6805287bea61d45f3c99f92078446`)
- `REF_ENV` — Environment variables reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/environment-variables.md`, sha256 `f31a9c291a16894350eafb8e9fc963d3361d18adf91ae15593031f060ed94de0`)
- `REF_SECURITY` — Security reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/security.md`, sha256 `3b1e40a8d28b17c9eb7e496a7ba88fbe04665e3e6ae02873a58b943e325ad504`)
- `REF_SETTINGS` — Settings reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/settings.md`, sha256 `4f207f2af61f6d905cf8e29d5e8b5225a54ff9fd40e9e839f2bef6491cd7d971`)
- `REF_CONFIGURATION` — Configuration reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/configuration.md`, sha256 `fc48d1ce7d885c5253222415fb7a4b46d75f80e6431eb924174657ff775099eb`)
- `REF_SKILLS` — Skills reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/skills.md`, sha256 `33ec6c9d030d08e738d94a5273bf0f2f0bee3f6d7cfb776b356a14c0dd04d89f`)
- `REF_PROMPT_TEMPLATES` — Prompt templates reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/prompt-templates.md`, sha256 `3ca3033678cd7f762d8bf4fff40e52e6c7fce3e5c6f24716105fa7fcbca60267`)
- `REF_THEMES` — Themes reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/themes.md`, sha256 `6f11eb43ca6dad4c71bcfa2fc72ac13c013e3cb9383688b88923e0139b2d097c`)
- `TZ` — bloodpi TZ requirements (`/home/anonymous/Projects/bloodpi/TZ.md`)
- `ORACLE_MANIFEST` — Frozen oracle manifest (`/home/anonymous/Projects/bloodpi/oracle/manifest.json`)

## Failure rules

- Any missing flag, command, alias, mode, thinking level, tool name or environment variable from the frozen token block fails contract review with exit 2 naming the missing surface and invariant. [src: CLI_HELP, REF_CLI]
- Contract changes that replace oracle-derived values with candidate behavior fail the frozen contract lock with exit 2 and require a dated oracle-backed revision. [src: ORACLE_MANIFEST, TZ]
- Unknown flags, conflicting modes and invalid config must exit 2 (or the reference-documented command class) before creating a session; any secret in output fails security review. [src: REF_CLI, REF_SECURITY]

## Frozen surface tokens

```text
# cli_flag
--provider
--model
--api-key
--system-prompt
--append-system-prompt
--mode
--print
-p
--continue
-c
--resume
-r
--session
--session-id
--fork
--session-dir
--agent-dir
--no-session
--name
-n
--models
--no-tools
-nt
--no-builtin-tools
-nbt
--tools
-t
--exclude-tools
-xt
--thinking
--extension
-e
--no-extensions
-ne
--no-mcp
--skill
--no-skills
-ns
--prompt-template
--no-prompt-templates
-np
--theme
--use-theme
--no-themes
--no-context-files
-nc
--export
--list-models
--verbose
--tui-mode
--approve
-a
--no-approve
-na
--offline
--help
-h
--version
-v
# cli_command
pi install
pi remove
pi uninstall
pi update
pi list
pi config
pi auth
pi mcp
pi auth login
pi auth logout
pi auth check
pi auth print-api-key
pi auth print-bearer-token
pi mcp add
pi mcp remove
pi mcp list
pi mcp login
pi mcp logout
# cli_mode
text
json
rpc
fullscreen
regular
# thinking_level
off
minimal
low
medium
high
xhigh
max
# builtin_tool
read
bash
powershell
edit
write
grep
find
ls
codemode
tool_search
# env_var
ANTHROPIC_AUTH_TOKEN
ANTHROPIC_API_KEY
ANTHROPIC_OAUTH_TOKEN
ANT_LING_API_KEY
OPENAI_API_KEY
AZURE_OPENAI_API_KEY
AZURE_OPENAI_BASE_URL
AZURE_OPENAI_RESOURCE_NAME
AZURE_OPENAI_API_VERSION
AZURE_OPENAI_DEPLOYMENT_NAME_MAP
DEEPSEEK_API_KEY
NVIDIA_API_KEY
GEMINI_API_KEY
GROQ_API_KEY
CEREBRAS_API_KEY
XAI_API_KEY
FIREWORKS_API_KEY
TOGETHER_API_KEY
BASETEN_API_KEY
OPENROUTER_API_KEY
AI_GATEWAY_API_KEY
ZAI_API_KEY
ZAI_CODING_CN_API_KEY
MISTRAL_API_KEY
MINIMAX_API_KEY
MOONSHOT_API_KEY
OPENCODE_API_KEY
KIMI_API_KEY
META_API_KEY
CLOUDFLARE_API_KEY
CLOUDFLARE_ACCOUNT_ID
CLOUDFLARE_GATEWAY_ID
QWEN_TOKEN_PLAN_TEAM_API_KEY
QWEN_TOKEN_PLAN_TEAM_CN_API_KEY
QWEN_TOKEN_PLAN_INDIVIDUAL_API_KEY
QWEN_TOKEN_PLAN_INDIVIDUAL_CN_API_KEY
XIAOMI_API_KEY
XIAOMI_TOKEN_PLAN_CN_API_KEY
XIAOMI_TOKEN_PLAN_AMS_API_KEY
XIAOMI_TOKEN_PLAN_SGP_API_KEY
AWS_PROFILE
AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY
AWS_BEARER_TOKEN_BEDROCK
AWS_REGION
PI_CODING_AGENT_DIR
PI_CODING_AGENT_SESSION_DIR
PI_PACKAGE_DIR
PI_OFFLINE
PI_SELF_UPDATE_COMMAND
PI_SHARE_VIEWER_URL
# exit_class
exit 0
exit 1
exit 2
```
