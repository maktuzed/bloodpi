# CLI contract

- The reference CLI surface is frozen from pi 1.12.0 `--help`, `docs/cli.md` and observed behavior.
- Required parity: flags and aliases, positional prompt handling, stdin behavior, `-p` print mode, `--mode json`, `--mode rpc`, session resume/fork/new selectors, model/thinking/tools/system-prompt flags, version/help output, exit codes and stdout/stderr split.
- Config discovery uses the same `~/.pi` paths and environment variables as reference; missing/invalid config errors and exit codes match reference.
- CLI parsing never prints secrets; credential values are redacted in diagnostics.
- A summary of supported flags, modes, config precedence and exit-code classes is recorded from reference output in task 02 and checked by fixtures in task 03.
- Unknown flags, missing flag values, conflicting modes and unreadable config produce reference-equivalent error classes and exit 2 (or the reference's documented exit code) without creating a session file.
