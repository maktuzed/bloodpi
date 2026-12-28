# RPC contract

- Transport: newline-delimited JSON messages over stdio in `--mode rpc`, matching reference framing and ordering.
- Commands and events cover session lifecycle, prompt/steer/follow-up, abort, model/thinking changes, tools, compaction, extension UI requests/responses, session queries, reload/replace-resources and errors.
- Every request id is correlated; unknown command and invalid payload produce structured error events with reference error classes; protocol never crashes the process.
- Event ordering invariants: no assistant/tool event before its turn start; abort emits terminal state and does not leave dangling tool calls; session mutations are flushed atomically.
- Extension UI RPC is part of the same protocol and is verified with an unmodified extension after task 25.
- Contracts are frozen from reference docs and recorded transcripts in task 02/03; any new command discovered during parity work appends a dated contract update before implementation.
