# rdd artifacts contract

## 1. TZ.md

- Holds purpose, architecture, FR/NFR requirements, constraints, use cases, epics, acceptance, priority and fixed contracts; no tasks, task checkboxes, checklists or evidence lines. [src: TZ]
- New stages append a dated section; old requirement text is not rewritten. [src: TZ]

## 2. TODO.md

- Index of stages and tasks only: one line per task with status box, ID, title, task file, dependencies/gates and scenario file; bad paths summarized, no `Feature:` or `Scenario:` lines. [src: TZ]
- Task rules: every task is a separate file; bad paths before happy paths; each bad path names error outcome and invariant; every task cites TZ requirements, contracts and scenarios. [src: TZ]

## 3. tasks/NN-slug.md

- Frontmatter fields `id`, `title`, `priority`, `status`, `depends_on`, `gate_out`, `tz`, `scenarios`, `contracts`, `files`. [src: TZ]
- Body sections Outcome, Subtasks with bad paths before happy paths, Exit gate and Verification evidence; active tasks own disjoint files. [src: TZ]

## 4. scenarios/*.feature

- Gherkin with `Feature:` and `Scenario:`; every scenario has Given, When, Then, priority tag `@P0`/`@P1` and `@bad`/`@happy`; bad scenarios precede happy and each names an `invariant:`. [src: TZ]
- Bad paths outnumber happy paths; every scenario maps to a task and contract with no orphan scenarios. [src: TZ]

## 5. card.json, ledger and evidence

- `card.json` pins agreed card fields `pin`, `picture`, `result`, `changes`, `stays`, `poc`, `mvp`, `risks`, `assumptions`, `acceptance`. [src: TZ]
- `ledger.jsonl` is append-only JSONL with `ts`, `action`, `task`, `status`, `note`; actions are `start`, `done`, `reopen`, `block`, `pass`, `review`, `card`. [src: TZ]
- Evidence format is `command or procedure | observed result | limits`; a done task requires two consecutive clean passes and an accepted review after its last start or reopen. [src: TZ]

## Evidence

- `TZ` — bloodpi TZ requirements (`/home/anonymous/Projects/bloodpi/TZ.md`)
- `ORACLE_MANIFEST` — Frozen oracle manifest (`/home/anonymous/Projects/bloodpi/oracle/manifest.json`)

## Failure rules

- Omitting any required artifact field, section, action or evidence rule fails completeness/validator checks with exit 2 naming the missing surface. [src: TZ]
- Editing TZ requirements, scenarios or evidence to weaken parity or hide gaps reopens affected tasks and blocks gates. [src: TZ]
- Contract fields must not be edited to match candidate behavior instead of oracle-backed artifacts; forbidden shortcut exits 2. [src: ORACLE_MANIFEST, TZ]

## Frozen surface tokens

```text
# rdd_action
start
done
reopen
block
pass
review
card
# rdd_rule
two consecutive clean passes
accepted review
Evidence format
command or procedure
```
