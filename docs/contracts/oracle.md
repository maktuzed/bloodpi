# Oracle contract

## Frozen reference

- Reference binary is installed pi 1.12.0 (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/bin/pi`) with bundled Node runtime and packages; the install, fixtures, recorded traffic and golden outputs are read-only. [src: ORACLE_MANIFEST, TZ]
- Oracle metadata records binary path, version, package integrity hashes, host OS/arch and generation command in `oracle/manifest.json` (`schema`, `corpus_id`, `generator_version`, `generation_command`, `oracle`, `probe`). [src: ORACLE_MANIFEST]
- No test, fixture or expected output is edited to make bloodpi pass; changes require a dated manifest revision and documented reason. [src: TZ, ORACLE_MANIFEST]

## Oracle harness

- `scripts/record_oracle.sh freeze` executes the real reference binary and Node runtime, verifies version 1.12.0, package metadata and six SHA-256 hashes, then writes the immutable manifest. [src: ORACLE_MANIFEST, ORACLE_PROBE]
- Missing/unexecutable paths, wrong versions, host mismatch and hash mismatches exit 2 and name the offending path; the harness never falls back to another pi or a hardcoded version string. [src: ORACLE_MANIFEST, ORACLE_PROBE]
- `scripts/record_oracle.sh verify` re-executes and re-hashes against the manifest; `record-probe` records deterministic CLI probes and requires `--force` to overwrite existing fixture; `probe` runs two fresh isolated sandboxes and exits 2 on non-identical normalized output or golden mismatch. [src: ORACLE_MANIFEST, ORACLE_PROBE]
- Probe environment is isolated (`env -i` equivalent clean env, fresh HOME/TMPDIR/XDG, fixed sandbox cwd, fixed PATH/LANG/TERM/NO_COLOR/CI); only the sandbox absolute path is normalized to `<SANDBOX>`, every other byte/exit status is compared exactly. [src: ORACLE_MANIFEST, ORACLE_PROBE]
- `scripts/record_oracle.sh selftest` runs bad-path and happy-path oracle tests; manifests are deterministic for identical inputs and hosts. [src: ORACLE_PROBE]

## Corpus layout

- `oracle/manifest.json` carries corpus id, reference version, hashes, host OS/arch, probe metadata and generator version; the recorded probe fixture is `oracle/probes/basic.json`. [src: ORACLE_MANIFEST, ORACLE_PROBE]
- Fixtures are categorized: cli, rpc, session, tools, providers, tui, extensions, packages, mcp, codemode, negative; every fixture names input state, command/action, expected exit/events/frames/bytes and normalization rules. [src: TZ, ORACLE_MANIFEST]
- The corpus is recorded once in task 03 from reference pi; later fixtures are added only by appending a new dated manifest revision and documenting the reason. [src: TZ, ORACLE_MANIFEST]

## Parity judge

- `scripts/parity_judge.*` runs a fixture against a candidate and exits 0 only on full match; any mismatch exits 2 and prints the first diff category and invariant. [src: TZ, ORACLE_MANIFEST]
- Normalization is limited to explicitly documented non-deterministic fields (timestamps, ids, terminal size/color quirks, temp paths) and never hides semantic differences. [src: TZ]
- A fixture passing only through a mock/fixture marker in product code is rejected by the judge self-test. [src: TZ]

## Stage gates

- Each stage exit runs the complete applicable fixture subset and prints a machine-readable summary plus a human summary. [src: TZ]
- Any failing or skipped mandatory fixture blocks the gate and all descendants with exit 2. [src: TZ]
- Contract changes require an oracle-backed dated revision; stale contract hashes fail the lock with exit 2 and report the forbidden shortcut. [src: ORACLE_MANIFEST]

## Evidence

- `ORACLE_MANIFEST` — Frozen oracle manifest (`/home/anonymous/Projects/bloodpi/oracle/manifest.json`)
- `TZ` — bloodpi TZ requirements (`/home/anonymous/Projects/bloodpi/TZ.md`)
- `ORACLE_PROBE` — Frozen oracle basic probe (`/home/anonymous/Projects/bloodpi/oracle/probes/basic.json`)

## Failure rules

- Omitting any oracle manifest field or rule token from the frozen token blocks fails completeness review with exit 2. [src: ORACLE_MANIFEST, ORACLE_PROBE]
- Oracle path drift, version/hash mismatch, probe non-determinism, hidden semantic normalization or fixture editing fails the oracle gate with exit 2. [src: ORACLE_MANIFEST, ORACLE_PROBE]
- Editing contract fields to match candidate behavior instead of oracle observations fails the frozen contract lock with exit 2. [src: ORACLE_MANIFEST]

## Frozen surface tokens

```text
# oracle_manifest_field
corpus_id
generator_version
generation_command
pi_bin
node_bin
host
hashes
probe
# oracle_rule
exit 2
immutable
normalization
read-only
```
