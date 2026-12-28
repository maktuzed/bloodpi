# TUI contract

- Terminal contract pinned from reference pi 1.12.0: raw mode, alt-screen/fullscreen behavior, resize, key sequences, paste, mouse support where reference supports it, ANSI color/theme handling and differential redraw invariants.
- Editor/keybindings/autocomplete/slash commands/history and line editing match reference keymaps and visible behavior.
- Rendering covers markdown, syntax highlight, diffs, tool outputs, thinking blocks, status/meters, sidebar/session lists, overlays/modals and settings/models panels.
- Golden frame tests compare normalized terminal cells/frames after deterministic scripted key input at fixed sizes; non-deterministic animations/timestamps are normalized explicitly.
- Clipboard and terminal setup behavior matches reference where platform support exists; failures degrade with reference diagnostics and do not crash the UI.
- Custom extension UI components are rendered via the extension bridge with observable parity in task 27.
- Frame latency is measured under the perf contract on the same host/terminal size.
