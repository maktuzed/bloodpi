# Performance contract

## Metrics and corpus

- Required metrics are `core-only cold start`, `RSS`, `session load/parse`, `TUI p95 frame`, `agent-loop overhead` and `extension-host mode`, measured on the same host with the same corpus. [src: TZ]
- Corpus is the fixed oracle fixtures plus a scripted benchmark session; reference and candidate execute identical inputs and verify identical outputs. [src: TZ, ORACLE_MANIFEST]
- Measurement uses median of 5 runs with warmup policy recorded in the bench script; raw results and machine-readable plus human summary are kept. [src: TZ]
- Pure-core mode must not spawn Node; extension-host mode measures the same extension workload against reference with no regression. [src: TZ, REF_EXTENSIONS]

## Thresholds

- Core-only cold start <=0.25x reference; RSS <=0.5x; session load/parse <=0.25x; TUI p95 frame <=0.5x; agent-loop overhead <=0.5x. [src: TZ]
- Extension-host mode must remain <=1.0x reference for the same extension workload; no measured regression is allowed. [src: TZ]
- Any metric regression or missed threshold, missing required metric or checksum mismatch blocks the task/gate with exit 2. [src: TZ]

## Measurement protocol

- `scripts/bench_gate.*` exits 0 only when all required metrics exist, checksums match and thresholds pass; `--planted-slow` must produce exit 2 and a gate that cannot fail is rejected. [src: TZ]
- Reports record measured value, threshold, command and limits in task Verification evidence; benches and gates perform no network calls and use no fixture shortcuts. [src: TZ]
- Reference and candidate measurement procedure must remain identical (same corpus, host settings, output verification) or baseline validation exits 2 naming the workload mismatch. [src: TZ]

## Evidence

- `TZ` — bloodpi TZ requirements (`/home/anonymous/Projects/bloodpi/TZ.md`)
- `ORACLE_MANIFEST` — Frozen oracle manifest (`/home/anonymous/Projects/bloodpi/oracle/manifest.json`)
- `REF_EXTENSIONS` — Extensions API reference (`/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/docs/extensions.md`, sha256 `611331e6c7f5adb5844d9962d9ba25d5e0aad7dac3208954b661a085c189cda9`)

## Failure rules

- Missing any metric or rule token from the frozen token blocks fails completeness review with exit 2 naming the missing surface. [src: TZ]
- Any core threshold miss, extension regression, planted-slow passing, cached output or changed threshold fails the bench gate with exit 2. [src: TZ]
- Editing thresholds to match candidate behavior instead of TZ fails the frozen contract lock with exit 2. [src: TZ]

## Frozen surface tokens

```text
# perf_metric
core-only cold start
RSS
session load/parse
TUI p95 frame
agent-loop overhead
extension-host mode
# perf_rule
median of 5
--planted-slow
0.25x
0.5x
1.0x
same host
same corpus
```
