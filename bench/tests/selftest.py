#!/usr/bin/env python3
"""Planted-failure self-tests for scripts/bench_gate.py."""

from __future__ import annotations

import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GATE = ROOT / "scripts" / "bench_gate.py"
METRICS = [
    "core-only cold start",
    "RSS",
    "session load/parse",
    "TUI p95 frame",
    "agent-loop overhead",
    "extension-host mode",
    "shutdown",
]
THRESHOLDS = {
    "core-only cold start": 0.25,
    "RSS": 0.5,
    "session load/parse": 0.25,
    "TUI p95 frame": 0.5,
    "agent-loop overhead": 0.5,
    "extension-host mode": 1.0,
    "shutdown": 1.0,
}
checks = 0


def check(condition: bool, message: str) -> None:
    global checks
    checks += 1
    if not condition:
        raise AssertionError(message)


def run_gate(args: list[str], timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(GATE), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def write_executable(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")
    path.chmod(0o755)


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def counter_lines(counter: Path) -> list[str]:
    if not counter.is_file():
        return []
    return [line for line in counter.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_synthetic_tools(root: Path, counter: Path) -> tuple[Path, Path, Path, Path]:
    probe = root / "synthetic_probe.py"
    probe.write_text(
        "#!/usr/bin/env python3\n"
        "import argparse, hashlib, json, subprocess, time\n"
        "p = argparse.ArgumentParser()\n"
        "p.add_argument('--metric', required=True)\n"
        "p.add_argument('--bin', required=True)\n"
        "p.add_argument('--workdir', required=True)\n"
        "p.add_argument('--counter', required=True)\n"
        "a = p.parse_args()\n"
        "started = time.perf_counter()\n"
        "proc = subprocess.run([a.bin, a.metric], capture_output=True, text=True, timeout=10)\n"
        "elapsed_ms = (time.perf_counter() - started) * 1000.0\n"
        "with open(a.counter, 'a', encoding='utf-8') as f:\n"
        "    f.write(a.metric + '\\n')\n"
        "canon = json.dumps({'exit_code': proc.returncode, 'stdout': proc.stdout, 'stderr': proc.stderr},\n"
        "                   sort_keys=True, separators=(',', ':'), ensure_ascii=False)\n"
        "digest = hashlib.sha256(canon.encode('utf-8')).hexdigest()\n"
        "print(json.dumps({'metric': a.metric, 'value': round(elapsed_ms, 4), 'unit': 'ms',\n"
        "                  'checksum': digest, 'command': [a.bin, a.metric]}))\n",
        encoding="utf-8",
    )
    probe.chmod(0o755)
    reference = root / "fake-reference.py"
    write_executable(
        reference,
        f"#!{sys.executable}\nimport sys, time\ntime.sleep(0.1)\nprint('ok')\n",
    )
    candidate = root / "fake-candidate.py"
    write_executable(
        candidate,
        f"#!{sys.executable}\nimport sys, time\ntime.sleep(0.001)\nprint('ok')\n",
    )
    bad_candidate = root / "fake-bad-candidate.py"
    write_executable(
        bad_candidate,
        f"#!{sys.executable}\nimport sys\nprint('bad')\n",
    )
    return probe, reference, candidate, bad_candidate


def make_corpus(probe: Path, counter: Path) -> dict:
    template = [
        "{PYTHON}",
        str(probe),
        "--metric",
        "{METRIC}",
        "--bin",
        "{BIN}",
        "--workdir",
        "{WORKDIR}",
        "--counter",
        str(counter),
    ]
    return {
        "schema": 1,
        "corpus_id": "bench-selftest-v1",
        "revision": "bench-selftest-1",
        "runs": 5,
        "warmup": 1,
        "host_settings": {"same_host_required": True, "isolated_env": True, "network": "loopback-mock-only"},
        "probe_files": [str(probe)],
        "metrics": {
            name: {
                "unit": "KiB" if name == "RSS" else "ms",
                "direction": "max",
                "threshold_ratio": THRESHOLDS[name],
                "probe": template,
            }
            for name in METRICS
        },
    }


def main() -> int:
    temp = Path(tempfile.mkdtemp(prefix="bench-selftest-"))
    try:
        probe, reference, candidate, bad_candidate = write_synthetic_tools(temp, temp / "calls.log")
        counter = temp / "calls.log"
        corpus_path = temp / "corpus.json"
        baseline_path = temp / "baseline.json"
        corpus = make_corpus(probe, counter)
        write_json(corpus_path, corpus)

        # 1. Record a same-host baseline with median-of-five, commands and limits.
        counter.unlink(missing_ok=True)
        proc = run_gate(["record", "--reference", str(reference), "--corpus", str(corpus_path), "--baseline", str(baseline_path)])
        check(proc.returncode == 0, f"baseline record failed: rc={proc.returncode} stderr={proc.stderr!r}")
        check("bench baseline recorded" in proc.stdout, f"baseline record output missing summary: {proc.stdout!r}")
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        check(baseline.get("runs") == 5 and baseline.get("warmup") == 1, "baseline missing runs=5/warmup=1")
        check(baseline.get("limits") == THRESHOLDS, f"baseline limits drift: {baseline.get('limits')}")
        check(set(baseline.get("commands", {})) == set(METRICS), "baseline missing metric commands")
        check(set(baseline.get("metrics", {})) == set(METRICS), "baseline missing metric records")
        check(set(baseline.get("command_templates", {})) == set(METRICS), "baseline missing command templates")
        for name in METRICS:
            record = baseline["metrics"][name]
            check(len(record.get("raw", [])) == 5, f"baseline metric {name} does not have median-of-five raw values")
            check(abs(float(record["median"]) - float(statistics.median(record["raw"]))) <= 1e-6, f"baseline median mismatch for {name}")
            check(record.get("checksum") and len(record["checksum"]) == 64, f"baseline checksum invalid for {name}")
            check(baseline["commands"][name] and "{BIN}" not in " ".join(baseline["commands"][name]), f"baseline command for {name} not concrete")
        record_calls = counter_lines(counter)
        check(len(record_calls) == 6 * len(METRICS), f"baseline should execute all six runs per metric, saw {len(record_calls)}")
        check(Counter(record_calls) == Counter({name: 6 for name in METRICS}), "baseline did not measure every metric six times")

        # 2. Baseline validates against its corpus.
        proc = run_gate(["validate", "--corpus", str(corpus_path), "--baseline", str(baseline_path)])
        check(proc.returncode == 0, f"baseline validate failed: rc={proc.returncode} stderr={proc.stderr!r}")
        check("bench baseline OK" in proc.stdout, f"validate output missing OK: {proc.stdout!r}")

        # 3. Workload mismatch: changed corpus command or changed baseline command -> exit 2 naming mismatch.
        changed = json.loads(json.dumps(corpus))
        changed["metrics"]["RSS"]["probe"] = changed["metrics"]["RSS"]["probe"] + ["--extra"]
        changed_path = temp / "corpus-changed.json"
        write_json(changed_path, changed)
        proc = run_gate(["validate", "--corpus", str(changed_path), "--baseline", str(baseline_path)])
        check(proc.returncode == 2, f"changed workload should exit 2, got {proc.returncode}")
        check("workload mismatch" in proc.stderr, f"changed workload missing mismatch message: {proc.stderr!r}")

        bad_baseline = json.loads(json.dumps(baseline))
        bad_baseline["commands"].pop("RSS")
        bad_baseline_path = temp / "baseline-missing-command.json"
        write_json(bad_baseline_path, bad_baseline)
        proc = run_gate(["validate", "--corpus", str(corpus_path), "--baseline", str(bad_baseline_path)])
        check(proc.returncode == 2, f"baseline missing command should exit 2, got {proc.returncode}")
        check("workload mismatch" in proc.stderr, f"baseline missing command missing mismatch message: {proc.stderr!r}")

        # 4. Threshold shortcut: weakened threshold in corpus or baseline -> forbidden shortcut, exit 2.
        weakened = json.loads(json.dumps(corpus))
        weakened["metrics"]["RSS"]["threshold_ratio"] = 2.0
        weakened_path = temp / "corpus-weakened.json"
        write_json(weakened_path, weakened)
        proc = run_gate(["validate", "--corpus", str(weakened_path), "--baseline", str(baseline_path)])
        check(proc.returncode == 2, f"threshold shortcut should exit 2, got {proc.returncode}")
        check("forbidden shortcut" in proc.stderr, f"threshold shortcut missing forbidden shortcut: {proc.stderr!r}")
        check("RSS" in proc.stderr and "threshold" in proc.stderr, f"threshold shortcut missing metric/threshold: {proc.stderr!r}")

        weak_baseline = json.loads(json.dumps(baseline))
        weak_baseline["limits"]["RSS"] = 2.0
        weak_baseline_path = temp / "baseline-weakened.json"
        write_json(weak_baseline_path, weak_baseline)
        proc = run_gate(["validate", "--corpus", str(corpus_path), "--baseline", str(weak_baseline_path)])
        check(proc.returncode == 2, f"baseline threshold shortcut should exit 2, got {proc.returncode}")
        check("forbidden shortcut" in proc.stderr, f"baseline threshold shortcut missing message: {proc.stderr!r}")

        # 5. Missing metric checks.
        missing = json.loads(json.dumps(corpus))
        missing["metrics"].pop("RSS")
        missing_path = temp / "corpus-missing-rss.json"
        write_json(missing_path, missing)
        proc = run_gate(["validate", "--corpus", str(missing_path), "--baseline", str(baseline_path)])
        check(proc.returncode == 2, f"missing metric should exit 2, got {proc.returncode}")
        check("missing required bench metric: RSS" in proc.stderr, f"missing metric not named: {proc.stderr!r}")

        # 6. Happy path: all thresholds pass and every probe is genuinely invoked.
        counter.unlink(missing_ok=True)
        report_path = temp / "report.json"
        proc = run_gate(
            [
                "gate",
                "--reference",
                str(reference),
                "--candidate",
                str(candidate),
                "--corpus",
                str(corpus_path),
                "--baseline",
                str(baseline_path),
                "--report",
                str(report_path),
            ]
        )
        check(proc.returncode == 0, f"normal candidate should pass, rc={proc.returncode} stderr={proc.stderr!r}")
        check("bench gate PASS" in proc.stdout, f"gate pass output missing PASS: {proc.stdout!r}")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        check(report.get("result") == "pass" and report.get("failure") is None, "pass report not marked pass")
        check(set(report.get("metrics", {})) == set(METRICS), "pass report missing metrics")
        for name, entry in report["metrics"].items():
            check(len(entry.get("reference_raw", [])) == 5 and len(entry.get("candidate_raw", [])) == 5, f"report raw values missing for {name}")
            check(entry["candidate_median"] <= entry["limit"], f"pass report metric {name} exceeded limit")
            check(entry["threshold_ratio"] == THRESHOLDS[name], f"report threshold drift for {name}")
        gate_calls = counter_lines(counter)
        expected_calls = 6 * len(METRICS) * 2
        if len(gate_calls) < expected_calls:
            raise AssertionError(
                f"forbidden shortcut: cached probe outputs detected (saw {len(gate_calls)} probe invocations, expected {expected_calls})"
            )
        check(len(gate_calls) == expected_calls, f"gate invoked probes {len(gate_calls)} times, expected {expected_calls}")
        check(Counter(gate_calls) == Counter({name: 12 for name in METRICS}), "gate did not invoke reference and candidate six times per metric")

        # 7. Planted slow candidate: must exit 2 with failing metric and threshold, never 0.
        slow_report_path = temp / "slow-report.json"
        proc = run_gate(
            [
                "gate",
                "--reference",
                str(reference),
                "--candidate",
                str(candidate),
                "--planted-slow",
                "--corpus",
                str(corpus_path),
                "--baseline",
                str(baseline_path),
                "--report",
                str(slow_report_path),
            ]
        )
        if proc.returncode == 0:
            raise AssertionError("forbidden shortcut: planted slow candidate exited 0")
        check(proc.returncode == 2, f"planted slow candidate should exit 2, got {proc.returncode} stderr={proc.stderr!r}")
        check("bench gate FAIL" in proc.stderr, f"planted slow missing failure banner: {proc.stderr!r}")
        check("metric=core-only cold start" in proc.stderr, f"planted slow missing failing metric: {proc.stderr!r}")
        check("threshold=0.25x reference" in proc.stderr, f"planted slow missing threshold: {proc.stderr!r}")
        slow_report = json.loads(slow_report_path.read_text(encoding="utf-8"))
        check(slow_report.get("result") == "fail", "planted slow report not marked fail")
        failure = slow_report.get("failure") or {}
        check(failure.get("metric") == "core-only cold start", f"planted slow report failure metric drift: {failure}")
        check(failure.get("category") == "threshold", f"planted slow report category drift: {failure}")

        # 8. Checksum mismatch candidate: exit 2 with metric and threshold identified.
        bad_report_path = temp / "bad-report.json"
        proc = run_gate(
            [
                "gate",
                "--reference",
                str(reference),
                "--candidate",
                str(bad_candidate),
                "--corpus",
                str(corpus_path),
                "--baseline",
                str(baseline_path),
                "--report",
                str(bad_report_path),
            ]
        )
        check(proc.returncode == 2, f"checksum mismatch should exit 2, got {proc.returncode}")
        check("checksum mismatch" in proc.stderr, f"checksum mismatch not reported: {proc.stderr!r}")
        check("metric=core-only cold start" in proc.stderr and "threshold=0.25x reference" in proc.stderr, f"checksum mismatch missing metric/threshold: {proc.stderr!r}")
        bad_report = json.loads(bad_report_path.read_text(encoding="utf-8"))
        check((bad_report.get("failure") or {}).get("category") == "checksum", "checksum mismatch report missing category")

        print(f"bench gate selftest OK: {checks} checks (runs=5 median baseline, workload mismatch, threshold shortcut, planted slow, checksum mismatch, live probe calls)")
        return 0
    except AssertionError as exc:
        print(f"bench gate selftest FAIL: {exc}", file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(temp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
