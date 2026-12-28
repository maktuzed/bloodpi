# Performance contract

## Metrics and corpus

- Metrics: core-only cold start, RSS after startup and after a scripted session, session load/parse time, TUI p95 frame time, agent-loop overhead with a mocked provider stream, extension-host mode overhead and shutdown time.
- Corpus: fixed fixtures from the oracle corpus plus a scripted benchmark session; same host, same workload, same output verification for reference and candidate.
- Measurement: median of at least 5 runs after warm-up policy recorded in the bench script; machine-readable raw results and summary.

## Thresholds

- Core-only must satisfy NFR-03: cold start <= 0.25x reference, RSS <= 0.5x, session load/parse <= 0.25x, TUI p95 frame <= 0.5x, agent-loop overhead <= 0.5x.
- Extension-host mode <= 1.0x reference for the same extension workload (no regression); pure-core mode must not spawn Node.
- Any metric regression or threshold miss blocks the task/gate.

## Gate discipline

- `scripts/bench_gate.*` exits 0 only when all required metrics exist, checksums match and thresholds pass; exits 2 on failure.
- A `--planted-slow` mode or planted regression fixture must produce exit 2; a gate that cannot fail is itself rejected.
- Reports record measured value, threshold, command and limits in task Verification evidence.
