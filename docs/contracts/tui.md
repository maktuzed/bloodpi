# TUI contract

## Terminal contract

- Terminal contract is pinned from reference `docs/tui.md`, `docs/terminal-setup.md` and `docs/keybindings.md`: raw mode, alt-screen/fullscreen vs regular mode, resize handling, key sequences, paste and mouse support where reference supports them. [src: REF_TUI, REF_TERMINAL, REF_KEYBINDINGS, REF_CLI]
- Exit, crash or signal restores the terminal (leaves alt-screen/raw mode, cursor and clipboard state sane) and reports reference-equivalent errors. [src: REF_TUI, REF_TERMINAL]
- Clipboard and terminal setup failures degrade with reference diagnostics and never crash the UI; platform-specific behavior matches reference where supported. [src: REF_TERMINAL, REF_TUI]

## Editor and commands

- Frozen keybinding actions are every token in `tui_keybinding`; user overrides load from `<agent-dir>/keybindings.json` with reference key syntax, modifiers and default/disable semantics. [src: REF_KEYBINDINGS, REF_CONFIGURATION]
- Frozen built-in slash commands are every token in `tui_slash_command`; extension commands, prompt templates and `/skill:name` add commands per resource rules. [src: REF_SLASH, REF_EXTENSIONS, REF_SKILLS, REF_PROMPT_TEMPLATES]
- Editor supports prompt history, cursor movement, yank/undo, paste, completion/autocomplete and multiline input with reference keymap and visible frame semantics. [src: REF_KEYBINDINGS, REF_TUI]
- `/hotkeys` shows active shortcuts; `/reload` reapplies keybindings/resources; session/model/thinking/tool/mcp/trust commands match reference behavior. [src: REF_KEYBINDINGS, REF_SLASH]

## Rendering and layouts

- Differential redraw covers markdown, syntax highlight, diffs, tool output, thinking blocks, status/meters, sidebar/session lists, overlays/modals, settings/models panels and themes with reference output at fixed terminal sizes. [src: REF_TUI, REF_THEMES, REF_SLASH]
- Rendering honors theme colors/styles and reference layout constraints; narrow resize does not overlap/clip content or leave stale screen regions. [src: REF_THEMES, REF_TUI]
- Conversation rendering preserves tool output truncation signatures, thinking visibility and streaming update semantics from the RPC event contract. [src: REF_JSON_EVENTS, REF_TOOL_TRUNCATE, REF_TUI]
- Custom extension UI components and overlays render through the bridge and match reference frames and input/cancel cleanup. [src: REF_EXTENSIONS, REF_RPC_UI]

## Golden frames and benchmarks

- Golden frame tests compare normalized terminal cells/frames from deterministic scripted key input at fixed sizes; normalization covers only explicitly documented animations/timestamps/terminal quirks and never semantic cells. [src: REF_TUI, ORACLE_MANIFEST, TZ]
- TUI p95 frame time is measured under the perf contract on the same host/size and must meet the core-only <=0.5x reference threshold. [src: TZ]
- Frame diffs, skipped scripted scenarios or frame p95 over budget block the TUI gate with exit 2. [src: REF_TUI, TZ]

## Evidence

- `REF_TUI` — TUI extension/component reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/tui.md`, sha256 `5fecd255d262bb2bb0746f0256c36aa6bdf686f8832bc2e7df180b78bb3f8181`)
- `REF_TERMINAL` — Terminal setup reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/terminal-setup.md`, sha256 `0fd10e0260b49e0c04b508d4b0eb4e9e0b8982311a0e5129927402d510614e3a`)
- `REF_KEYBINDINGS` — Keybindings reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/keybindings.md`, sha256 `36cdf6bd70b027cd3333fe8254c6ebfb35d81684c7ddfc7d5435ebc16aeb45d2`)
- `REF_CLI` — Command Line reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/cli.md`, sha256 `e5fdf380a7de0e2ff8e46c2b5704c02d1357f69665df3bfb871594244cf41f14`)
- `REF_CONFIGURATION` — Configuration reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/configuration.md`, sha256 `fc48d1ce7d885c5253222415fb7a4b46d75f80e6431eb924174657ff775099eb`)
- `REF_SLASH` — Slash commands reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/slash-commands.md`, sha256 `8d44fc21253e7f0cdd468d0484e6a6ed50cc90f3e2b639d9e804a00f1ea93080`)
- `REF_EXTENSIONS` — Extensions API reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/extensions.md`, sha256 `611331e6c7f5adb5844d9962d9ba25d5e0aad7dac3208954b661a085c189cda9`)
- `REF_SKILLS` — Skills reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/skills.md`, sha256 `33ec6c9d030d08e738d94a5273bf0f2f0bee3f6d7cfb776b356a14c0dd04d89f`)
- `REF_PROMPT_TEMPLATES` — Prompt templates reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/prompt-templates.md`, sha256 `3ca3033678cd7f762d8bf4fff40e52e6c7fce3e5c6f24716105fa7fcbca60267`)
- `REF_THEMES` — Themes reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/themes.md`, sha256 `6f11eb43ca6dad4c71bcfa2fc72ac13c013e3cb9383688b88923e0139b2d097c`)
- `REF_JSON_EVENTS` — JSON event stream reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/json.md`, sha256 `f103191816fdcf3627dfc98b89acad8a28eee737697130ddaeb2581131213543`)
- `REF_TOOL_TRUNCATE` — Tool truncation source (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/tools/truncate.js`, sha256 `544b9c46a87e0bc2751919ce6ef37a47038cdbee5655b3723e7c24fe7a4db5ae`)
- `REF_RPC_UI` — RPC extension UI reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/rpc-extension-ui.md`, sha256 `3c6f2c6edfc8b1ace6642343727aef97a7e9234c85509850921b52d6ff09a48e`)
- `ORACLE_MANIFEST` — Frozen oracle manifest (`/home/anonymous/Projects/bloodpi/oracle/manifest.json`)
- `TZ` — bloodpi TZ requirements (`/home/anonymous/Projects/bloodpi/TZ.md`)

## Failure rules

- Missing any keybinding action, slash command or TUI feature token from the frozen token blocks fails review with exit 2 naming the missing surface. [src: REF_KEYBINDINGS, REF_SLASH, REF_TUI]
- Any terminal left raw/alt-screen, unhandled escape/EOF crash, overlapping/clipped resize, stale overlay or frame diff fails the TUI gate with exit 2. [src: REF_TUI, REF_TERMINAL, TZ]
- Editing keymaps/commands/contract values to match candidate behavior instead of reference fails the frozen contract lock with exit 2. [src: REF_KEYBINDINGS, ORACLE_MANIFEST]

## Frozen surface tokens

```text
# tui_keybinding
tui.editor.cursorUp
tui.editor.cursorDown
tui.editor.historyPrevious
tui.editor.historyNext
tui.editor.cursorLeft
tui.editor.cursorRight
tui.editor.cursorWordLeft
tui.editor.cursorWordRight
tui.editor.cursorLineStart
tui.editor.cursorLineEnd
tui.editor.jumpForward
tui.editor.jumpBackward
tui.editor.pageUp
tui.editor.pageDown
tui.editor.deleteCharBackward
tui.editor.deleteCharForward
tui.editor.deleteWordBackward
tui.editor.deleteWordForward
tui.editor.deleteToLineStart
tui.editor.deleteToLineEnd
tui.editor.yank
tui.editor.yankPop
tui.editor.undo
tui.input.newLine
tui.input.submit
tui.input.tab
tui.input.copy
tui.select.up
tui.select.down
tui.select.pageUp
tui.select.pageDown
tui.select.confirm
tui.select.cancel
tui.altScreen.pageUp
tui.altScreen.pageDown
tui.altScreen.halfPageUp
tui.altScreen.halfPageDown
tui.altScreen.lineUp
tui.altScreen.lineDown
tui.altScreen.previousPrompt
tui.altScreen.nextPrompt
tui.altScreen.search
tui.altScreen.searchNext
tui.altScreen.searchPrevious
tui.altScreen.searchClose
tui.altScreen.top
tui.altScreen.bottom
app.interrupt
app.clear
app.exit
app.suspend
app.editor.external
app.clipboard.pasteImage
app.session.new
app.session.tree
app.session.fork
app.session.resume
app.session.togglePath
app.session.toggleSort
app.session.toggleNamedFilter
app.session.rename
app.session.delete
app.session.deleteNoninvasive
app.model.select
app.model.cycleForward
app.model.cycleBackward
app.models.save
app.thinking.cycle
app.thinking.save
app.thinking.toggle
app.tools.expand
app.message.copy
app.message.followUp
app.message.dequeue
app.tree.foldOrUp
app.tree.unfoldOrDown
app.tree.editLabel
app.tree.toggleLabelTimestamp
app.tree.filter.default
app.tree.filter.noTools
app.tree.filter.userOnly
app.tree.filter.labeledOnly
app.tree.filter.all
app.tree.filter.cycleForward
app.tree.filter.cycleBackward
app.models.enableAll
app.models.clearAll
app.models.toggleProvider
app.models.reorderUp
app.models.reorderDown
# tui_slash_command
/settings
/model
/thinking
/scoped-models
/login
/logout
/llama
/new
/resume
/name
/session
/tree
/fork
/clone
/compact
/import
/copy
/export
/share
/bug
/trust
/mcp
/reload
/hotkeys
/changelog
/quit
# tui_feature
raw mode
alt-screen
resize
differential redraw
markdown
syntax highlight
diff
thinking
sidebar
overlay
clipboard
```
