# bloodpi

`bloodpi` is a clean-room native rewrite of the `pi` 1.12.0 coding-agent core in
[Blood](https://github.com/anomalyco/blood) 0.0.25. It targets drop-in parity with
the frozen reference `pi` 1.12.0 oracle: CLI, JSONL RPC, sessions, providers,
built-in tools, TUI and the Node compatibility host for unmodified TypeScript
extensions, npm packages, MCP and codemode.

The authoritative requirements live in `TZ.md`; the task plan is `TODO.md` and
`tasks/`; frozen interface contracts are in `docs/contracts/`.

## Current scaffold (P0 / MVP-0)

Task 06 establishes the workspace scaffold and offline two-tier build. The
scaffold binary currently implements only `--version` and `--help`:

```sh
scripts/build.sh dev       # fast unoptimized scaffold -> build/dev/bloodpi
scripts/build.sh release   # optimized scaffold      -> build/release/bloodpi
scripts/build.sh           # builds both modes
build/release/bloodpi --version   # bloodpi 0.0.0-p0
```

The Blood package manifest is `package.blood`; the entry module is
`src/main.blood`. Future core modules live under `src/core/` as listed in the
P0–P4 task files.

## Offline build and write confinement

`scripts/build.sh` requires the locally installed `blood-0.0.25` toolchain
(override with `BLOOD_BIN`) and never downloads toolchains, packages or other
inputs. Build state and compiler caches are confined to `.blood/` inside the
workspace (`BLOOD_DB`, `HOME`, `TMPDIR`, `BLOOD_OBJ_CACHE=off`) and artifacts
go to `build/` unless an in-workspace `--out` is passed. It exits 2 naming the
missing offline dependency or forbidden output path when:

- the Blood 0.0.25 binary is missing or the wrong version;
- an output path escapes the workspace (including through a symlink);
- an output path points into the frozen `oracle/` tree;
- the toolchain reports a network/toolchain dependency during the build.

`--out PATH` is accepted for a single `dev` or `release` mode; `all` builds the
two default artifacts. Both modes are built with `--frozen` and `--db` pointing
inside the workspace.

## P0 deterministic CI gate

`scripts/ci.sh` is the blocking WAVE-EXIT P0 gate. It runs offline and checks:

- workspace completeness: frozen oracle manifest and probe, all 16 corpus
  fixtures with checksums and categories, bench baseline/corpus/session/probes,
  contract lock/references/tests, scripts, scaffold manifest and source;
- two-tier offline scaffold build (`dev` and `release`);
- `blood check`, `blood lint` and `blood test` on the scaffold;
- the MVP-0 demo (`--version` on both artifacts and `--help` on release);
- oracle verification and oracle self-tests;
- full golden corpus offline replay verification;
- parity judge self-tests and the live reference candidate across all 16 fixtures;
- bench baseline validation and planted-slow/checksum self-tests;
- contract completeness/review checks and tests, parity unit tests and
  `todo.py validate`.

The gate fails closed with exit 2 if any required fixture, artifact or check is
missing, corrupt, skipped (`--skip`, `--fixture-skip`, or the corresponding
`BLOODPI_CI_*`/`CI_*` environment variables) or fails. It also pins the frozen
oracle tree and `scripts/build.sh`; tampering with either, or with a golden
fixture checksum, exits 2 with `forbidden shortcut` naming the changed artifact.
`scripts/build.sh` defends the oracle tree the same way before and after each
build, and rejects output paths that escape the workspace or enter `oracle/`
with `forbidden shortcut`/`forbidden output path`. A passing run prints human
and machine-readable summaries and writes the deterministic stage report to
`build/p0/ci-report.json`:

```sh
scripts/ci.sh
make ci
```

## Layout

| Path | Purpose |
|---|---|
| `package.blood`, `src/main.blood` | Blood package manifest and scaffold entry |
| `Makefile`, `flake.nix`, `scripts/build.sh` | Offline dev/release builds and clean targets |
| `scripts/ci.sh` | Deterministic P0 WAVE-EXIT gate and stage report |
| `oracle/` | Frozen `pi 1.12.0` manifest, oracle harness and 16-fixture golden corpus |
| `scripts/parity_judge.py` | Deterministic fixture/normalization comparator and self-tests |
| `scripts/bench_gate.py`, `bench/` | Same-host benchmark baseline, thresholds and planted-slow gate |
| `docs/contracts/` | Frozen CLI, RPC, session, tools, providers, extension, TUI, perf, security and RDD contracts |
| `tests/`, `oracle/tests/`, `oracle/corpus/tests/` | Harness, generator and judge tests |

## Constraints

- The reference `pi 1.12.0` install and its oracle fixtures are read-only; no
  fixture, golden output or scenario is weakened to make a candidate pass.
- Gates use loopback mock providers only and perform no external network calls.
- The Node runtime is allowed only as the compatibility host for unmodified
  TypeScript extensions, npm packages, MCP and codemode, never in pure core mode.
- Session, settings and package formats stay byte-compatible with `pi` so
  switching between `bloodpi` and reference `pi` is the rollback mechanism.
