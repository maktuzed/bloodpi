# Built-in tools contract

## Frozen tool names

- Built-in tool names are `read`, `bash`, `powershell`, `edit`, `write`, `grep`, `find`, `ls`, plus `codemode` and `tool_search` when enabled; tool exposure and default enablement follow reference help and docs. [src: CLI_HELP, REF_CLI]
- Every tool definition carries a TypeBox/JSON input schema, path resolution, cwd/environment inheritance, timeout/abort behavior, output formatting, truncation metadata and error class matching reference. [src: REF_TOOL_INDEX, REF_TOOL_BASH, REF_TOOL_READ]
- Tool results carry reference-identical metadata (`content` blocks, `details`, error flags, truncation/full-output fields) needed by sessions, judge fixtures and TUI rendering. [src: REF_TOOL_INDEX, REF_MESSAGE_TYPES]

## Per-tool behavior

- `bash`: input `command` string and optional finite positive `timeout` seconds (max 2147483647s, no default); spawns reference shell command transport, checks cwd exists with documented error, combines stdout/stderr stream order, returns exit_code/wall_time_seconds/output/truncated/full_output_path/full_output_error; timeout raises `timeout:<seconds>` and aborts kill the process tree; structured `output` caps at 1MB. [src: REF_TOOL_BASH, REF_TOOL_OUTPUT]
- `read`: input `path`, optional 1-indexed `offset` and `limit`; streams regular files (snapshot size), selects lines, decodes UTF-8 preserving BOM, processes supported images into the reference image block/note shape, never treats images as text, and aborts close streams without unhandled errors. [src: REF_TOOL_READ, REF_IMAGE_PROCESS, REF_TOOL_PATH]
- `edit` applies exact text replacement with precondition validation; `write` creates/overwrites files; both use the shared file-mutation queue and path resolution, and failed preconditions or aborts leave the target file byte-unchanged. [src: REF_TOOL_EDIT, REF_TOOL_WRITE, REF_TOOL_PATH]
- `grep` searches file contents read-only and caps each match line at 500 chars; `find` matches glob paths read-only; `ls` lists directory entries read-only; all use reference path resolution and deterministic ordering/formatting. [src: REF_TOOL_GREP, REF_TOOL_FIND, REF_TOOL_LS, REF_TOOL_PATH]
- `powershell` mirrors the shell contract on Windows; `codemode` runs JavaScript that calls other tools (including `Promise.allSettled`) and returns only script output; `tool_search` declares deferred tools for the next model call. [src: CLI_HELP, REF_CLI, REF_CODEMODE, REF_MCP]

## Atomic writes and failure invariants

- Truncation is two independent limits, whichever hits first: 2000 lines and 50KB default, with head truncation for reads never returning partial lines and tail truncation for bash preserving the end/partial first-line edge case; grep line cap is 500 chars. [src: REF_TOOL_TRUNCATE, REF_TOOL_READ, REF_TOOL_BASH]
- Output accumulator and bash progress updates follow reference throttling and partial-result semantics; large outputs remain bounded and do not OOM or hang. [src: REF_TOOL_OUTPUT, REF_TOOL_BASH]
- Path resolution distinguishes relative vs absolute paths, working directory, missing paths and images according to reference `path-utils`; path traversal/absolute paths match reference semantics. [src: REF_TOOL_PATH, REF_SECURITY]
- Any failed edit/write, timeout, abort, invalid timeout or missing cwd returns the reference error result and preserves target files/process cleanup invariants. [src: REF_TOOL_EDIT, REF_TOOL_WRITE, REF_TOOL_BASH]

## Evidence

- `CLI_HELP` — Captured reference pi 1.12.0 --help stdout (`/home/anonymous/Projects/bloodpi/docs/contracts/reference/cli-help.txt`, sha256 `a65d16908686f828362c079524559d84f99e3240a6846461aac1eaa16dc7e88a`)
- `REF_CLI` — Command Line reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/cli.md`, sha256 `e5fdf380a7de0e2ff8e46c2b5704c02d1357f69665df3bfb871594244cf41f14`)
- `REF_TOOL_INDEX` — Built-in tool registry source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/index.js`, sha256 `16a517a54e2aa1386fada22cbef63205ca11463394f95fd20d74bee6fb2898a3`)
- `REF_TOOL_BASH` — Built-in bash tool source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/bash.js`, sha256 `07c0e2c592f3509dfe5a401395e5bf081a4a7ceb6ff8b6e2fbffe0be6b19117d`)
- `REF_TOOL_READ` — Built-in read tool source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/read.js`, sha256 `37ae69474d3a4d030a4e8ceb8aa585f6b1f558f3b069b65522d1afd80e61a777`)
- `REF_MESSAGE_TYPES` — Message types reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/message-types.md`, sha256 `4dc1befb84d59716cfa561a52c3208cd7b9805409258ae296ecf507c3128e7c6`)
- `REF_TOOL_OUTPUT` — Tool output accumulator source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/output-accumulator.js`, sha256 `c0a41d07ce6aa75d2459b853cb77b450852763ad478f471dc3178bba71e45215`)
- `REF_IMAGE_PROCESS` — Image processing source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/utils/image-process.js`, sha256 `275b252679b76476d7f83042a9771c77d46321b9d7a3e20e1f8365b2eff2254e`)
- `REF_TOOL_PATH` — Tool path resolution source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/path-utils.js`, sha256 `75d55797a544df10f27e18a7ec9abcc54df0f6a317b6810b2c22e224cb2c3088`)
- `REF_TOOL_EDIT` — Built-in edit tool source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/edit.js`, sha256 `1c5e4f22c4db848ea213eaf9cd387873a7a22da40875a97b8f89867f3b6ceeed`)
- `REF_TOOL_WRITE` — Built-in write tool source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/write.js`, sha256 `0e9daec15a5001cafe651db391aed63a463c346d29b60e6dc91ef09477fd22f5`)
- `REF_TOOL_GREP` — Built-in grep tool source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/grep.js`, sha256 `0b6c32476d121e7c04a61e329578bcca1aaded7ac7ce2334fc697aaa31216925`)
- `REF_TOOL_FIND` — Built-in find tool source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/find.js`, sha256 `bf8105047a9b47c6b8fb991507031069ba49f379b8fa85fb7ba4b75dd81b3f8e`)
- `REF_TOOL_LS` — Built-in ls tool source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/ls.js`, sha256 `fb1bbe31a6fdf87ddd4dfef434eb703bf523ba6a7e36f5fad1756d38938e0e5c`)
- `REF_CODEMODE` — Codemode reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/codemode.md`, sha256 `ffd8b93467de58c3910fa7f72876ccce2216e3d909efb8e4c3d34fb4b022d1a1`)
- `REF_MCP` — MCP reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/mcp.md`, sha256 `5c5c8b16c86712d7da73734e01b2c3de545ccda50424d4b860134c3f97eca748`)
- `REF_TOOL_TRUNCATE` — Tool truncation source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/truncate.js`, sha256 `544b9c46a87e0bc2751919ce6ef37a47038cdbee5655b3723e7c24fe7a4db5ae`)
- `REF_SECURITY` — Security reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/security.md`, sha256 `3b1e40a8d28b17c9eb7e496a7ba88fbe04665e3e6ae02873a58b943e325ad504`)
- `TZ` — bloodpi TZ requirements (`/home/anonymous/Projects/bloodpi/TZ.md`)
- `ORACLE_MANIFEST` — Frozen oracle manifest (`/home/anonymous/Projects/bloodpi/oracle/manifest.json`)

## Failure rules

- Omitting any tool name, truncation constant (2000, 50KB, 500) or behavior area from the frozen token block fails completeness review with exit 2 naming the missing surface. [src: CLI_HELP, REF_TOOL_TRUNCATE]
- A tool that leaves a partial file, orphan process, partial line on head truncation, image decoded as text, or truncated metadata mismatch fails the tools gate with exit 2. [src: REF_TOOL_READ, REF_TOOL_BASH, TZ]
- Editing contract thresholds to match candidate behavior instead of reference source fails the frozen contract lock with exit 2. [src: REF_TOOL_TRUNCATE, ORACLE_MANIFEST]

## Frozen surface tokens

```text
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
# truncation_constant
2000
50KB
500
# tool_behavior_area
input schema
path resolution
cwd
environment
timeout
abort
exit code
stdout
stderr
image
offset
limit
atomic
```
