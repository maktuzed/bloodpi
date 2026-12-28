# bloodpi — rdd workspace index

Current state: **11 / 40 tasks done (27.5%)**, P0 complete, P1 active; next ready task is **12** (Anthropic Messages and Gemini providers). Progress, module, provider, verification and benchmark tables live in [README.md](README.md).

- `card.json` — pinned result card (`bloodpi-plan-v1`, turn `owner-agreement-1`).
- `TZ.md` — requirements FR-01..FR-20 and NFR-01..NFR-12, architecture, boundaries, epics, acceptance and fixed contracts.
- `TODO.md` — index of 40 leaf tasks in five stages (P0 foundation -> P1 headless core -> P2 TUI -> P3 extensions/packages/MCP/codemode -> P4 full parity/cutover), blocking gates G01..G40 and four WAVE-EXIT gates.
- `tasks/` — one task file per leaf task with outcome, bad/happy subtasks, exit gate and evidence.
- `scenarios/` — bad-first Gherkin scenarios for each task.
- `docs/contracts/` — frozen compatibility contracts (oracle, CLI, RPC, session, tools, providers, extensions bridge, TUI, perf, security, rdd artifacts).
- `ledger.jsonl` — append-only state journal with start, clean pass, review and done evidence.
- `scripts/todo.py` — deterministic rdd tracker/validator.

## Next step

Run:

```sh
cd /home/anonymous/Projects/bloodpi
python3 scripts/todo.py validate
python3 scripts/todo.py status
python3 scripts/todo.py next
```

Task `12` is the next ready leaf; every later task waits for its predecessor gate. Follow the ten-step rdd task pipeline in `SKILL.md`: analysis with MA (if available), design, improvement x5, TDD, implementation, review, two clean passes, commit and evidence. Retrospectives are mandatory every two completed tasks and at every stage boundary.
