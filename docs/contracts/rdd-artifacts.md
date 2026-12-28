# rdd artifacts contract

Frozen formats for the bloodpi rdd workspace. This contract copies the rdd skill rules and binds them to the bloodpi plan.

## 1. TZ.md

- Holds FR and NFR requirements plus fixed sections: purpose, architecture, constraints, use cases, epics, acceptance, priority and contracts.
- No tasks, task checkboxes, task or story definitions, checklists or evidence lines.
- New stages append a dated section; old requirement text is not rewritten.

## 2. TODO.md

- Index of stages and tasks only.
- One line per task: status box, ID, title, task file, dependencies/gates, scenario file.
- Bad paths are summarized on the line; Gherkin stays in `scenarios/`; no `Feature:` or `Scenario:` lines.

## 3. tasks/NN-slug.md

Frontmatter fields: `id`, `title`, `priority`, `status`, `depends_on`, `gate_out`, `tz`, `scenarios`, `contracts`, `files`.
Body sections: Outcome, Subtasks with bad paths before happy paths, Exit gate, Verification evidence.
Bad paths name the error outcome and the invariant preserved. Active tasks own disjoint files.

## 4. scenarios/*.feature

Gherkin with `Feature:` and `Scenario:`. Every scenario has `Given`, `When`, `Then`, priority tag `@P0` or `@P1`, and `@bad` or `@happy`. Bad scenarios precede happy scenarios and each names an `invariant:`. Bad paths outnumber happy paths.

## 5. card.json, ledger and evidence

- `card.json` pins the agreed card: `pin`, `picture`, `result`, `changes`, `stays`, `poc`, `mvp`, `risks`, `assumptions`, `acceptance`.
- `ledger.jsonl` is append-only JSONL with `ts`, `action`, `task`, `status`, `note`.
- Evidence format: `command or procedure | observed result | limits`.
- A done task requires two consecutive clean passes and an accepted review after its last start or reopen.
