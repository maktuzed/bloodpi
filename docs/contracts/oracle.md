# Oracle contract

## Frozen reference

- Reference binary: installed pi 1.12.0 (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/bin/pi`) with its bundled Node runtime and packages.
- The reference install, fixture corpus, recorded wire traffic and golden outputs are read-only. No test, fixture or expected output is edited to make bloodpi pass.
- Oracle metadata records the binary path, version, package integrity, host OS/arch and generation command.

## Oracle harness

- `scripts/record_oracle.sh freeze`: executes the real reference binary and Node runtime, verifies version `1.12.0`, package metadata and all six SHA-256 hashes, then writes `oracle/manifest.json` with `corpus_id`, `generator_version`, `generation_command`, host OS/arch and hashes.
- Missing/unexecutable paths, wrong versions, host mismatch and hash mismatches exit 2 and name the offending path; the harness never falls back to another `pi` or to a hardcoded version string.
- `scripts/record_oracle.sh verify [--manifest PATH]`: re-executes and re-hashes the reference install against the frozen manifest; any mismatch exits 2.
- `scripts/record_oracle.sh record-probe --out PATH [--force]`: records the deterministic CLI probe (`--version`, `--help`) for a new manifest revision; `--force` is required to overwrite an existing fixture.
- `scripts/record_oracle.sh probe --fixture PATH`: runs the fixture twice in separate fresh sandboxes and exits 2 on non-identical normalized output or on any difference from the recorded golden. It runs with `env -i`-equivalent clean environment (`PATH=/usr/bin:/bin`, fresh `HOME`/`TMPDIR`/`XDG_*`, `LANG=C.UTF-8`, `TERM=dumb`, `NO_COLOR=1`, `CI=1`) and a fixed sandbox cwd.
- `scripts/record_oracle.sh selftest`: runs the bad-path and happy-path tests in `oracle/tests/test_oracle.py`.
- The only probe normalization is replacing the per-run sandbox absolute path with `<SANDBOX>`; every other byte of stdout, stderr and exit status is compared exactly.

## Corpus layout

- `oracle/manifest.json`: corpus id, reference version, hashes, host OS/arch and generator version.
- Fixtures are categorized: cli, rpc, session, tools, providers, tui, extensions, packages, mcp, codemode, negative.
- Every fixture names its input state, command/action, expected exit code/events/frames/bytes and normalization rules.
- The corpus is recorded once in task 03 from reference pi; later tasks add fixtures only by appending a new dated manifest revision and documenting the reason.

## Parity judge

- `scripts/parity_judge.*` runs a fixture against a candidate binary and exits 0 only on full match; any mismatch exits 2 and prints the first diff category and invariant.
- Normalization is limited to explicitly documented non-deterministic fields (timestamps, ids, terminal size/color quirks, temp paths) and never hides semantic differences.
- A fixture that passes only through a mock/fixture marker in product code is rejected by the judge self-test.

## Stage gates

- Each stage exit runs the complete applicable fixture subset and prints a machine-readable summary plus a human summary.
- Any failing or skipped mandatory fixture blocks the gate and all descendants.
