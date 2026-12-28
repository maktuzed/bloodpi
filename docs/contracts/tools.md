# Built-in tools contract

- Built-in tools and names are frozen from reference pi 1.12.0: bash, read, edit, write, grep, find, ls.
- For each tool the contract pins input schema, path resolution, cwd/environment inheritance, timeout/abort behavior, output formatting, truncation thresholds, image handling and error classes.
- bash executes through the same shell/environment contract as reference and returns exit code, stdout/stderr truncation and signal/timeout diagnostics identically.
- read supports text and image files; images are returned as the same content blocks/encoding shape as reference and are never decoded as text.
- edit/write are atomic on disk where reference preserves invariants; edits failing precondition checks leave the target file unchanged.
- Large outputs preserve the observable signature (truncation marker, byte/line limits) and do not OOM or hang.
- Tool results carry reference-identical metadata needed by sessions and TUI rendering.
