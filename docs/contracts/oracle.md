# Oracle contract

## Frozen reference

- Reference binary: installed pi 1.12.0 (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/bin/pi`) with its bundled Node runtime and packages.
- The reference install, fixture corpus, recorded wire traffic and golden outputs are read-only. No test, fixture or expected output is edited to make bloodpi pass.
- Oracle metadata records the binary path, version, package integrity, host OS/arch and generation command.

## Corpus layout

- `oracle/manifest.json`: corpus id, reference version, hashes and generator version.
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
