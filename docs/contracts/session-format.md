# Session format contract

- Session files are JSONL under the shared pi session directory, using reference pi 1.12.0 header/version/message/entry schemas.
- All entry types are covered: session header, messages, tool calls/results, thinking/reasoning, compaction and branch summaries, labels, custom entries, model/thinking state and migration markers.
- Read path accepts every fixture recorded by the oracle including legacy versions and malformed inputs; malformed input yields the reference diagnostic and never corrupts valid files.
- Write path uses atomic temp-file + fsync + rename for session mutations; crash/kill -9/ENOSPC leaves either the old valid file or the new valid file, never a truncated file.
- Resume, fork, tree navigation, labels and compaction replay produce byte-identical normalized session files to reference where ordering is deterministic.
- Rollback invariant: reference pi 1.12.0 opens any session written by bloodpi without conversion or error.
