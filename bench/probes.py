#!/usr/bin/env python3
"""Single-run workload probes for scripts/bench_gate.py.

Each invocation measures one metric for one binary in an isolated workdir and
prints one JSON object: {"metric", "value", "unit", "checksum", "command"}.
The same probe code and arguments are used for the reference and candidate.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import pty
import re
import resource
import select
import shutil
import signal
import struct
import subprocess
import sys
import termios
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CORPUS_TOOL_DIR = ROOT / "oracle" / "corpus"
if str(CORPUS_TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(CORPUS_TOOL_DIR))
import corpus_tool  # noqa: E402

MANIFEST_PATH = ROOT / "oracle" / "manifest.json"
BENCH_DIR = ROOT / "bench"
SESSION_FILE = BENCH_DIR / "session.jsonl"


def fail(message: str) -> None:
    print(f"bench probe error: {message}", file=sys.stderr)
    raise SystemExit(2)


def canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def checksum_output(exit_code: int, stdout: str, stderr: str, extra: Any = None) -> str:
    return sha256_text(canonical({"exit_code": exit_code, "stdout": stdout, "stderr": stderr, "extra": extra}))


def bench_env(workdir: Path, pty_mode: bool = False) -> dict[str, str]:
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(workdir / "home"),
        "TMPDIR": str(workdir / "tmp"),
        "XDG_CONFIG_HOME": str(workdir / "cfg"),
        "XDG_CACHE_HOME": str(workdir / "cache"),
        "XDG_DATA_HOME": str(workdir / "data"),
        "PI_CODING_AGENT_DIR": str(workdir / "agent"),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "TERM": "xterm-256color" if pty_mode else "dumb",
        "NO_COLOR": "1",
        "CI": "1",
    }
    for key in ("HOME", "TMPDIR", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "PI_CODING_AGENT_DIR"):
        Path(env[key]).mkdir(parents=True, exist_ok=True)
    return env


def manifest() -> dict:
    return corpus_tool.load_manifest(MANIFEST_PATH)


def run_file_backed(
    cmd: list[str],
    env: dict[str, str],
    cwd: Path,
    timeout: float = 30.0,
) -> dict[str, Any]:
    out_path = cwd / ".probe-stdout"
    err_path = cwd / ".probe-stderr"
    started = time.perf_counter()
    before_rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    try:
        with out_path.open("wb") as out_f, err_path.open("wb") as err_f:
            proc = subprocess.run(
                cmd,
                cwd=str(cwd),
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=out_f,
                stderr=err_f,
                timeout=timeout,
            )
    except FileNotFoundError as exc:
        fail(f"binary not found for command {cmd[0]!r}: {exc}")
    except PermissionError as exc:
        fail(f"binary not executable {cmd[0]!r}: {exc}")
    except subprocess.TimeoutExpired:
        fail(f"command timed out after {timeout}s: {cmd[0]}")
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    after_rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    stdout = out_path.read_text(encoding="utf-8", errors="replace") if out_path.exists() else ""
    stderr = err_path.read_text(encoding="utf-8", errors="replace") if err_path.exists() else ""
    return {
        "exit_code": proc.returncode,
        "stdout": stdout,
        "stderr": stderr,
        "wall_ms": elapsed_ms,
        "maxrss_kb": max(before_rss, after_rss),
    }


def write_models(workdir: Path, port: int) -> None:
    agent = workdir / "agent"
    agent.mkdir(parents=True, exist_ok=True)
    (agent / "models.json").write_text(json.dumps(corpus_tool.MODELS_CONFIG(port), indent=2) + "\n", encoding="utf-8")


def read_fixture_input(fixture_id: str) -> dict:
    category, name = fixture_id.split("/", 1)
    fixture = json.loads((ROOT / "oracle" / "corpus" / "fixtures" / category / f"{name}.json").read_text(encoding="utf-8"))
    return fixture["input"]


def result(metric: str, value: float, unit: str, checksum: str, command: list[str]) -> None:
    print(canonical({"metric": metric, "value": round(float(value), 4), "unit": unit, "checksum": checksum, "command": command}))


def probe_cold_start(binary: Path, workdir: Path, metric: str) -> None:
    env = bench_env(workdir)
    cmd = [str(binary), "--version"]
    run = run_file_backed(cmd, env, workdir)
    ctx = corpus_tool.make_ctx(workdir, None, manifest())
    stdout = corpus_tool.normalize_text(run["stdout"], ctx)
    stderr = corpus_tool.normalize_text(run["stderr"], ctx)
    if run["exit_code"] != 0:
        fail(f"cold start exited {run['exit_code']}: {stderr.strip()}")
    checksum = checksum_output(run["exit_code"], stdout, stderr)
    value = run["wall_ms"] if metric == "core-only cold start" else run["maxrss_kb"]
    unit = "ms" if metric == "core-only cold start" else "KiB"
    result(metric, value, unit, checksum, ["{BIN}", "--version"])


def probe_session_load(binary: Path, workdir: Path) -> None:
    env = bench_env(workdir)
    out_html = workdir / "export.html"
    cmd = [str(binary), "--export", str(SESSION_FILE), str(out_html)]
    run = run_file_backed(cmd, env, workdir)
    if run["exit_code"] != 0:
        fail(f"session export exited {run['exit_code']}: {run['stderr'].strip()}")
    if not out_html.is_file():
        fail("session export did not produce the requested HTML output")
    ctx = corpus_tool.make_ctx(workdir, None, manifest())
    stdout = corpus_tool.normalize_text(run["stdout"], ctx)
    stderr = corpus_tool.normalize_text(run["stderr"], ctx)
    html_sha = hashlib.sha256(out_html.read_bytes()).hexdigest()
    checksum = checksum_output(run["exit_code"], stdout, stderr, html_sha)
    result("session load/parse", run["wall_ms"], "ms", checksum, ["{BIN}", "--export", "<BENCH_SESSION>", "<TMP>/export.html"])


def probe_headless(binary: Path, workdir: Path, mode: str) -> None:
    provider = corpus_tool.MockProvider(mode, False)
    try:
        write_models(workdir, provider.port)
        env = bench_env(workdir)
        fixture_id = "headless/text" if mode == "text" else "extensions/tool"
        fixture_input = read_fixture_input(fixture_id)
        if mode == "extension":
            ext_dir = workdir / "agent" / "extensions"
            ext_dir.mkdir(parents=True, exist_ok=True)
            (ext_dir / "hello.ts").write_text(corpus_tool.EXTENSION_SOURCE, encoding="utf-8")
        args = []
        for arg in fixture_input["argv"]:
            if arg == "{PI}":
                args.append(str(binary))
            else:
                args.append(arg)
        work_cwd = workdir / "cwd"
        work_cwd.mkdir(parents=True, exist_ok=True)
        run = run_file_backed(args, env, work_cwd, timeout=60.0)
        if run["exit_code"] != 0:
            fail(f"{fixture_id} exited {run['exit_code']}: {run['stderr'].strip()[:200]}")
        ctx = corpus_tool.make_ctx(workdir, provider.port, manifest())
        stdout = corpus_tool.normalize_text(run["stdout"], ctx)
        stderr = corpus_tool.normalize_text(run["stderr"], ctx)
        checksum = checksum_output(run["exit_code"], stdout, stderr)
        if mode == "text":
            if stdout != "Hello\n":
                fail(f"agent loop probe output drift: expected 'Hello\\n', got {stdout[:120]!r}")
            label = "agent-loop overhead"
        else:
            if "hello-from-extension" not in stdout:
                fail("extension host probe output missing hello-from-extension tool result")
            label = "extension-host mode"
        result(label, run["wall_ms"], "ms", checksum, [a if a != str(binary) else "{BIN}" for a in args])
    finally:
        provider.stop()


def spawn_tui(binary: Path, workdir: Path, provider: corpus_tool.MockProvider) -> tuple[subprocess.Popen, int, dict[str, str], Path]:
    write_models(workdir, provider.port)
    env = bench_env(workdir, pty_mode=True)
    cwd = workdir / "cwd"
    cwd.mkdir(parents=True, exist_ok=True)
    fixture_input = read_fixture_input("tui/startup")
    cmd = [str(binary) if arg == "{PI}" else arg for arg in fixture_input["argv"]]
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        env=env,
        stdin=slave,
        stdout=slave,
        stderr=slave,
        close_fds=True,
        start_new_session=True,
    )
    os.close(slave)
    return proc, master, env, cwd


def drain_until_idle(master: int, deadline: float, idle_seconds: float = 0.25) -> tuple[bytes, float]:
    data = bytearray()
    last_output = None
    while time.time() < deadline:
        ready, _, _ = select.select([master], [], [], 0.05)
        if ready:
            try:
                chunk = os.read(master, 65536)
            except OSError:
                break
            if not chunk:
                break
            data += chunk
            last_output = time.time()
        elif last_output is not None and time.time() - last_output >= idle_seconds:
            break
    return bytes(data), (last_output or time.time())


def stop_tui(proc: subprocess.Popen, master: int) -> int:
    try:
        proc.wait(timeout=0.2)
    except subprocess.TimeoutExpired:
        try:
            proc.terminate()
            proc.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                pass
            proc.wait(timeout=0.5)
    try:
        while True:
            ready, _, _ = select.select([master], [], [], 0.0)
            if not ready:
                break
            if not os.read(master, 65536):
                break
    except OSError:
        pass
    try:
        os.close(master)
    except OSError:
        pass
    return int(proc.returncode or 0)


def spawn_startup_frame(binary: Path, workdir: Path, provider: corpus_tool.MockProvider) -> tuple[subprocess.Popen, int, bytes, dict]:
    proc, master, env, cwd = spawn_tui(binary, workdir, provider)
    deadline = time.time() + 10.0
    frame, _ = drain_until_idle(master, deadline)
    if not frame:
        stop_tui(proc, master)
        fail("TUI probe produced no startup frame")
    ctx = corpus_tool.make_ctx(workdir, provider.port, manifest())
    normalized = corpus_tool.normalize_text(frame.decode("utf-8", errors="replace"), ctx, cursor=True)
    return proc, master, frame, {"normalized": normalized, "ctx": ctx, "env": env, "cwd": cwd}


def probe_tui(binary: Path, workdir: Path, metric: str) -> None:
    provider = corpus_tool.MockProvider("text", False)
    try:
        proc, master, frame, meta = spawn_startup_frame(binary, workdir, provider)
        try:
            if metric == "TUI p95 frame":
                latencies: list[float] = []
                for index, key in enumerate(b"abcdefghij"):
                    started = time.perf_counter()
                    os.write(master, bytes([key]))
                    got = False
                    deadline = time.time() + 2.0
                    while time.time() < deadline:
                        ready, _, _ = select.select([master], [], [], 0.05)
                        if ready:
                            try:
                                chunk = os.read(master, 65536)
                            except OSError:
                                chunk = b""
                            if chunk:
                                latency = (time.perf_counter() - started) * 1000.0
                                latencies.append(latency)
                                got = True
                                while True:
                                    ready_more, _, _ = select.select([master], [], [], 0.02)
                                    if not ready_more:
                                        break
                                    try:
                                        if not os.read(master, 65536):
                                            break
                                    except OSError:
                                        break
                                break
                    if not got:
                        fail(f"TUI frame probe timed out waiting for redraw after key {index}")
                latencies.sort()
                p95_index = min(len(latencies) - 1, max(0, int(0.95 * len(latencies)) - 1))
                value = latencies[p95_index]
                status = stop_tui(proc, master)
                checksum = checksum_output(0, meta["normalized"], "", {"exit_hint": status, "latencies": len(latencies)})
                result(metric, value, "ms", checksum, ["{BIN}", "<TUI 80x24>", "<10 keypresses>"])
            else:  # shutdown
                started = time.perf_counter()
                os.write(master, b"\x03")
                time.sleep(0.03)
                os.write(master, b"\x03")
                while proc.poll() is None and time.perf_counter() - started < 5.0:
                    try:
                        ready, _, _ = select.select([master], [], [], 0.05)
                        if ready:
                            os.read(master, 65536)
                    except OSError:
                        break
                elapsed_ms = (time.perf_counter() - started) * 1000.0
                status = stop_tui(proc, master)
                if status != 0:
                    fail(f"TUI shutdown probe exited {status}")
                checksum = checksum_output(status, meta["normalized"], "")
                result(metric, elapsed_ms, "ms", checksum, ["{BIN}", "<TUI 80x24>", "Ctrl+C", "Ctrl+C"])
        except BaseException:
            stop_tui(proc, master)
            raise
    finally:
        provider.stop()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metric", required=True)
    parser.add_argument("--bin", required=True)
    parser.add_argument("--workdir", required=True)
    args = parser.parse_args()
    binary = Path(args.bin).resolve()
    if not binary.is_file():
        fail(f"missing target binary: {binary}")
    if not os.access(binary, os.X_OK):
        fail(f"target binary is not executable: {binary}")
    workdir = Path(args.workdir).resolve()
    if workdir.exists():
        shutil.rmtree(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    metric = args.metric
    if metric in ("core-only cold start", "RSS"):
        probe_cold_start(binary, workdir, metric)
    elif metric == "session load/parse":
        probe_session_load(binary, workdir)
    elif metric == "agent-loop overhead":
        probe_headless(binary, workdir, "text")
    elif metric == "extension-host mode":
        probe_headless(binary, workdir, "extension")
    elif metric in ("TUI p95 frame", "shutdown"):
        probe_tui(binary, workdir, metric)
    else:
        fail(f"unknown bench metric: {metric}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
