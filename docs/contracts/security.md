# Security contract

- Credentials/tokens/API keys are read only from reference-compatible sources and are never emitted in logs, session files (unless reference stores provider metadata without secrets), judge reports, telemetry or test artifacts.
- Redaction rules cover headers, query parameters, auth URLs and tool output; a planted canary secret fixture must never appear in candidate output or reports.
- Local compatibility-host IPC uses an authenticated channel (random token/peer checks) on loopback/stdio only; no unauthenticated network listener.
- Extension host subprocesses inherit sanitized environment as defined by reference compatibility; child processes are terminated on shutdown/timeout.
- Shell/tool execution safety and refusal/error behavior match reference; path traversal/absolute-path semantics match reference.
- Bench/judge scripts perform no network calls for gates; live-provider checks are opt-in and never part of deterministic gates.
