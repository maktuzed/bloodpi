# Session format contract

## Session header and versions

- Sessions are JSONL files under `~/.pi/agent/sessions/--<path>--/<timestamp>_<session-id>.jsonl`; `<path>` strips the leading separator and replaces `/`, `\` and `:` with `-`. [src: REF_SESSION_FORMAT, REF_SESSIONS]
- `SessionHeader` is the first line with `type:"session"`, version, id, ISO timestamp and cwd; optional `parentSession` records fork/clone/new-session parent. [src: REF_SESSION_FORMAT]
- Version 1 is a linear legacy sequence auto-migrated on load; version 2 adds tree `id`/`parentId`; version 3 renames `hookMessage` role to `custom`; current loaded/written version is 3. [src: REF_SESSION_FORMAT, REF_SESSION_FORMAT]
- Session entries base fields are `type`, `id` (usually 8-char hex, UUID fallback), `parentId` (null at root) and ISO timestamp; nested message timestamp is Unix milliseconds. [src: REF_SESSION_FORMAT]
- Entry timestamps/ids are normalized only as documented non-deterministic fields in fixtures; repeated saves preserve ordering and stable fields byte-identically. [src: REF_SESSION_FORMAT, ORACLE_MANIFEST]

## Entry types

- All entry names and JSONL types in the frozen token blocks are covered: `SessionHeader` (`session`), `SessionMessageEntry` (`message`), `ModelChangeEntry` (`model_change`), `ThinkingLevelChangeEntry` (`thinking_level_change`), `UsageEntry` (`usage`), `CompactionEntry` (`compaction`), `ContextEditEntry` (`context_edit`), `BranchSummaryEntry` (`branch_summary`), `CustomEntry` (`custom`), `CustomMessageEntry` (`custom_message`), `LabelEntry` (`label`) and `SessionInfoEntry` (`session_info`). [src: REF_SESSION_FORMAT]
- Message entries persist AgentMessage with prompt/tool loadout: system messages carry sections/toolsAdded/toolsRemoved patches; later changes replay by patching sections by name and adding/removing tools. [src: REF_SESSION_FORMAT, REF_MESSAGE_TYPES]
- `ModelChangeEntry` records provider/modelId (including virtual model selection); `ThinkingLevelChangeEntry` records thinkingLevel; latest entry on active branch is effective. [src: REF_SESSION_FORMAT, REF_VIRTUAL_MODELS]
- `UsageEntry` records `kind`, provider, model and usage not attached to a message, contributes to session totals and is hidden from the conversation tree; unknown `kind` values are retained. [src: REF_SESSION_FORMAT]
- `CompactionEntry` has required `firstKeptEntryId`, summary, tokensBefore, optional systemMessage/usage/details/fromHook; retain-none stores its own id; `BranchSummaryEntry` has fromId/summary and optional usage/details/fromHook. [src: REF_SESSION_FORMAT, REF_COMPACTION]
- `ContextEditEntry` targets an earlier context-producing entry; `replacement:null` omits it from future model context while raw history/UI/export/accounting stay unchanged; non-null replaces content; latest edit on active branch wins and edits are branch-relative. [src: REF_SESSION_FORMAT]
- `CustomEntry` persists extension state and does not enter LLM context (virtual-model router state uses `customType:"pi.virtual-model-state"`); `CustomMessageEntry` enters context with content, display and optional details. [src: REF_SESSION_FORMAT, REF_VIRTUAL_MODELS]
- `LabelEntry` sets/clears bookmark labels by targetId; `SessionInfoEntry` stores display name from `/name`, `--name`/`-n` or `pi.setSessionName()`. [src: REF_SESSION_FORMAT, REF_SESSIONS]

## Message and content types

- Base message classes are `SystemMessage`, `UserMessage`, `AssistantMessage` and `ToolResultMessage`; coding-agent extensions are `BashExecutionMessage`, `CustomMessage`, `BranchSummaryMessage` and `CompactionSummaryMessage`. [src: REF_MESSAGE_TYPES]
- Content classes are `TextContent`, `ImageContent`, `ThinkingContent` and `ToolCall`; assistant messages include api/provider/model/usage/stopReason/timestamp and newer messages also thinkingLevel. [src: REF_MESSAGE_TYPES, REF_SESSION_FORMAT]
- Tool results include toolCallId, toolName, content and isError; system messages carry prompt sections and tool declarations/patches; usage records provider token/cost fields. [src: REF_MESSAGE_TYPES, REF_SESSION_FORMAT]
- Message fields and content blocks round-trip losslessly through session JSONL; unknown optional fields are preserved where reference preserves them and never silently dropped on load/save. [src: REF_MESSAGE_TYPES, REF_SESSION_FORMAT]

## Tree, context and migration invariants

- Entries form a tree via id/parentId: root has parentId null, branching creates new children from earlier entries, the leaf is the current position, and resetLeaf/branchWithSummary may create multiple roots. [src: REF_SESSION_FORMAT]
- Context building walks leaf to root; if one or more CompactionEntry values exist, it starts with latest compaction, keeps non-system entries from firstKeptEntryId up to compaction, and entries after compaction; projection then applies latest context_edit per target. [src: REF_SESSION_FORMAT, REF_COMPACTION]
- Loading legacy v1/v2 sessions migrates to v3 in memory/on save without corrupting raw data; malformed JSONL yields reference diagnostic and never drops or overwrites a valid session. [src: REF_SESSION_FORMAT, REF_SESSIONS]
- Writes use temp-file + fsync + rename so crash, kill -9 or ENOSPC leaves either old valid file or new valid file; resume/fork/tree/label/compaction writes remain readable by reference pi 1.12.0 without conversion. [src: REF_SESSION_FORMAT, REF_SESSIONS, TZ]

## Evidence

- `REF_SESSION_FORMAT` — Session file format reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/session-format.md`, sha256 `c2e26cb0da0d72eab1f875ba19ac29d6c958314bc42302c0921d7c8afe4f8a0a`)
- `REF_SESSIONS` — Sessions reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/sessions.md`, sha256 `9c2f3e11ec9ef40c404686f407aea4d7c60eb22848c3fa3ef26d6f79b2ee62cd`)
- `ORACLE_MANIFEST` — Frozen oracle manifest (`/home/anonymous/Projects/bloodpi/oracle/manifest.json`)
- `REF_MESSAGE_TYPES` — Message types reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/message-types.md`, sha256 `4dc1befb84d59716cfa561a52c3208cd7b9805409258ae296ecf507c3128e7c6`)
- `REF_VIRTUAL_MODELS` — Virtual models reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/virtual-models.md`, sha256 `5ab04dee3b3712b317522bb0784e28a3fef2e6b7fe1aeb1c1ca27778685a38f7`)
- `REF_COMPACTION` — Compaction reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/compaction.md`, sha256 `b5b23d10bb86d8ab32b67f80a7e57febd953222c6da6fd422ae91d232ef28faf`)
- `TZ` — bloodpi TZ requirements (`/home/anonymous/Projects/bloodpi/TZ.md`)

## Failure rules

- Missing any entry name, JSONL type, message/content class or documented field fails completeness review with exit 2 naming the missing surface. [src: REF_SESSION_FORMAT, REF_MESSAGE_TYPES]
- Partial/corrupt writes, silent migration data loss, context_edit applied to raw history, or a session reference pi cannot open are blocking failures (exit 2). [src: REF_SESSION_FORMAT, TZ]
- Any contract edit not backed by the reference source hashes fails the frozen contract lock with exit 2. [src: ORACLE_MANIFEST]

## Frozen surface tokens

```text
# session_entry_name
SessionHeader
SessionMessageEntry
ModelChangeEntry
ThinkingLevelChangeEntry
UsageEntry
CompactionEntry
ContextEditEntry
BranchSummaryEntry
CustomEntry
CustomMessageEntry
LabelEntry
SessionInfoEntry
# session_jsonl_type
session
message
model_change
thinking_level_change
usage
compaction
context_edit
branch_summary
custom
custom_message
label
session_info
# message_class
TextContent
ImageContent
ThinkingContent
ToolCall
SystemMessage
UserMessage
AssistantMessage
ToolResultMessage
BashExecutionMessage
CustomMessage
BranchSummaryMessage
CompactionSummaryMessage
# content_class
TextContent
ImageContent
ThinkingContent
ToolCall
```
