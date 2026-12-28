# RPC contract

## Frozen RPC surface

- RPC mode is `pi --mode rpc`; it uses strict JSONL records on stdin/stdout with four record families: command, `response`, session events and extension UI records. [src: REF_RPC, REF_RPC_COMMANDS, REF_RPC_UI]
- Frozen command names are every token in `rpc_command`: prompt, steer, follow_up, abort, clear_queue, new_session, state/messages, model/thinking/queue/compaction/retry, bash/abort_bash, session stats/export/switch/fork/clone/entries/tree/name and get_commands. [src: REF_RPC_COMMANDS]
- Frozen extension UI requests are `select`, `confirm`, `input`, `editor`, `notify`, `setStatus`, `setWidget`, `setTitle` and `set_editor_text`; responses include value, confirmation and cancellation shapes. [src: REF_RPC_UI]
- Frozen session/RPC event names are every token in `rpc_event`, covering agent/turn, message streaming, tool execution, queue/state, compaction, retries, summary retries, bash streaming and extension UI. [src: REF_JSON_EVENTS, REF_RPC]
- Streaming `message_update` carries delta-only `assistantMessageEvent` records (`start`, text/thinking/toolcall start/delta/end, `done`, `error`); consumers replace partial content with authoritative end/message_end data. [src: REF_JSON_EVENTS]
- RPC-only `bash_execution_update` streams output chunks and repeats the originating bash command id when present; final response may carry truncated output. [src: REF_JSON_EVENTS, REF_RPC_COMMANDS]

## Framing and correlation

- Every stdin command is one complete JSON object terminated by LF; readers split only on LF, accept optional preceding CR, and never split on U+2028/U+2029 inside JSON strings. [src: REF_RPC]
- Every command may carry optional string `id`; a matching response repeats `id` and carries `command`, `success` and either `data` or `error`; command handling is asynchronous so clients correlate by id, not arrival order. [src: REF_RPC, REF_RPC_COMMANDS]
- Successful prompt responses report disposition (`started`, queued, handled, etc.); a `handled` prompt starts no run and the client must not wait for `agent_settled`; clients subscribe before prompting to avoid missing fast completion. [src: REF_RPC, REF_RPC_COMMANDS]
- Stdout is protocol-only; diagnostics and logs go to stderr; stdout/stdin backpressure is honored so a non-reading client cannot silently deadlock the core. [src: REF_RPC]
- Malformed JSON produces a `response` with command `parse`, success false and no request id; failed commands produce one response with `success: false` and reference error string; unknown commands invalid payloads never crash the process. [src: REF_RPC, REF_RPC_COMMANDS]
- Shutdown is orderly on stdin EOF, SIGTERM or SIGHUP; first EOF/signal waits for pending work and second signal exits immediately; `ctx.shutdown()` exits now or after current command/run settles per reference. [src: REF_RPC]

## Event ordering

- No assistant, tool or message event is emitted before its turn/run start; `agent_end` ends one low-level run and `agent_settled` means no automatic retry/compaction/queue work remains. [src: REF_JSON_EVENTS, REF_RPC]
- Tool events form matched `tool_execution_start` / optional updates / `tool_execution_end` keyed by `toolCallId`; aborts emit terminal events and never leave dangling tool calls. [src: REF_JSON_EVENTS, REF_RPC]
- Compaction events use reasons `manual`, `threshold` or `overflow`; `compaction_end` contains result on success, `aborted` true when cancelled, `errorMessage` on failure and `willRetry` when overflow recovery will retry. [src: REF_JSON_EVENTS, REF_COMPACTION]
- Retry events follow `auto_retry_start`/`auto_retry_end` and summarization retry schedule/start/finished sequences; provider errors and aborts after prompt acceptance appear in the message/event stream, not the prompt command response. [src: REF_JSON_EVENTS, REF_RPC]
- `queue_update`, `entry_appended`, `session_info_changed`, `thinking_level_changed` reflect complete current state; session mutations are flushed atomically before terminal events. [src: REF_JSON_EVENTS, REF_SESSION_FORMAT]
- Extension UI requests correlate by id and receive exactly one `extension_ui_response` (or cancellation); they do not produce a normal command response. [src: REF_RPC_UI, REF_RPC]

## Evidence

- `REF_RPC` — RPC mode reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/rpc.md`, sha256 `54e29df00e080c962df4fbb516dc441a9ce6805287bea61d45f3c99f92078446`)
- `REF_RPC_COMMANDS` — RPC commands reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/rpc-commands.md`, sha256 `a9b930a96292138e3f06dc9d1346294814eb481b83d77ac705e5047ff7abc2b9`)
- `REF_RPC_UI` — RPC extension UI reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/rpc-extension-ui.md`, sha256 `3c6f2c6edfc8b1ace6642343727aef97a7e9234c85509850921b52d6ff09a48e`)
- `REF_JSON_EVENTS` — JSON event stream reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/json.md`, sha256 `f103191816fdcf3627dfc98b89acad8a28eee737697130ddaeb2581131213543`)
- `REF_COMPACTION` — Compaction reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/compaction.md`, sha256 `b5b23d10bb86d8ab32b67f80a7e57febd953222c6da6fd422ae91d232ef28faf`)
- `REF_SESSION_FORMAT` — Session file format reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/session-format.md`, sha256 `c2e26cb0da0d72eab1f875ba19ac29d6c958314bc42302c0921d7c8afe4f8a0a`)
- `TZ` — bloodpi TZ requirements (`/home/anonymous/Projects/bloodpi/TZ.md`)

## Failure rules

- Missing any frozen command, UI request, record type or event fails review with exit 2 naming the missing surface and invariant. [src: REF_RPC_COMMANDS, REF_JSON_EVENTS]
- Wrong framing (splitting Unicode separators, non-LF JSON, stderr mixed into protocol) or response id correlation failure exits gate with exit 2 and the first mismatching record category. [src: REF_RPC]
- A protocol error, abort or crash must never corrupt a session file or leave an uncorrelated response/dangling tool call; such behavior fails the RPC gate. [src: REF_RPC, REF_JSON_EVENTS, TZ]

## Frozen surface tokens

```text
# rpc_command
prompt
steer
follow_up
abort
clear_queue
new_session
get_state
get_messages
set_model
cycle_model
get_available_models
set_thinking_level
cycle_thinking_level
get_available_thinking_levels
set_steering_mode
set_follow_up_mode
compact
set_auto_compaction
set_auto_retry
abort_retry
bash
abort_bash
get_session_stats
export_html
switch_session
fork
clone
get_fork_messages
get_entries
get_tree
get_last_assistant_text
set_session_name
get_commands
# rpc_ui_request
select
confirm
input
editor
notify
setStatus
setWidget
setTitle
set_editor_text
# rpc_event
agent_start
agent_end
agent_settled
turn_start
turn_end
message_start
message_update
message_end
tool_execution_start
tool_execution_update
tool_execution_end
queue_update
entry_appended
session_info_changed
thinking_level_changed
compaction_start
compaction_end
auto_retry_start
auto_retry_end
summarization_retry_scheduled
summarization_retry_attempt_start
summarization_retry_finished
bash_execution_update
extension_ui_request
extension_ui_response
# rpc_record_type
command
response
extension_ui_request
extension_ui_response
```
