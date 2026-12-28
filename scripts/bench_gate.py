#!/usr/bin/env python3
"""Honest same-host benchmark baseline recorder and threshold gate."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import platform
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CORPUS = ROOT / "bench" / "corpus.json"
DEFAULT_BASELINE = ROOT / "bench" / "baseline.json"
DEFAULT_MANIFEST = ROOT / "oracle" / "manifest.json"
BENCH_TESTS = ROOT / "bench" / "tests" / "selftest.py"

REQUIRED_METRICS = (
    "core-only cold start",
    "RSS",
    "session load/parse",
    "TUI p95 frame",
    "agent-loop overhead",
    "extension-host mode",
)
EXTRA_METRICS = ("shutdown",)
FROZEN_THRESHOLDS: dict[str, float] = {
    "core-only cold start": 0.25,
    "RSS": 0.5,
    "session load/parse": 0.25,
    "TUI p95 frame": 0.5,
    "agent-loop overhead": 0.5,
    "extension-host mode": 1.0,
    "shutdown": 1.0,
}
METRIC_ORDER = REQUIRED_METRICS + EXTRA_METRICS
RUNS = 5
PLANTED_SLOW_DELAY_SECONDS = 0.12


class BenchError(Exception):
    def __init__(self, message: str, category: str = "workload", metric: str = "", threshold: float | None = None, detail: str = ""):
        super().__init__(message)
        self.message = message
        self.category = category
        self.metric = metric
        self.threshold = threshold
        self.detail = detail


def fail(message: str, category: str = "workload", metric: str = "", threshold: float | None = None, detail: str = "") -> None:
    raise BenchError(message, category=category, metric=metric, threshold=threshold, detail=detail)


def print_error(error: BenchError) -> None:
    if error.category == "threshold":
        threshold = f"{error.threshold}x reference" if error.threshold is not None else "unknown"
        print(
            f"bench gate FAIL: metric={error.metric} threshold={threshold} detail={error.detail or error.message}",
            file=sys.stderr,
        )
    elif error.category == "forbidden":
        print(f"bench gate error: forbidden shortcut: {error.message}", file=sys.stderr)
    else:
        print(f"bench gate error: {error.message}", file=sys.stderr)


def canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path, label: str) -> dict:
    if not path.is_file():
        fail(f"missing {label}: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"invalid {label} {path}: {exc}")
    if not isinstance(data, dict):
        fail(f"{label} must be a JSON object: {path}")
    return data


def host_info() -> dict:
    return {
        "arch": platform.machine(),
        "os": platform.system(),
        "python": platform.python_version(),
        "cpu_count": os.cpu_count() or 0,
    }


def resolve_probe_file(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else (ROOT / path)


def load_corpus(path: Path) -> dict:
    corpus = load_json(path, "bench corpus")
    if corpus.get("schema") != 1:
        fail(f"unsupported bench corpus schema: {corpus.get('schema')!r}")
    if not isinstance(corpus.get("corpus_id"), str) or not corpus["corpus_id"]:
        fail("bench corpus missing corpus_id")
    if not isinstance(corpus.get("revision"), str) or not corpus["revision"]:
        fail("bench corpus missing revision")
    if corpus.get("runs") != RUNS:
        fail(f"bench corpus runs must be {RUNS} (median-of-five), got {corpus.get('runs')!r}")
    warmup = corpus.get("warmup")
    if not isinstance(warmup, int) or warmup < 0:
        fail("bench corpus warmup must be a non-negative integer")
    host_settings = corpus.get("host_settings")
    if not isinstance(host_settings, dict):
        fail("bench corpus missing host_settings")
    for key, expected in (("same_host_required", True), ("isolated_env", True), ("network", "loopback-mock-only")):
        if host_settings.get(key) != expected:
            fail(f"workload mismatch: host_settings.{key} must be {expected!r}, got {host_settings.get(key)!r}")
    probe_files = corpus.get("probe_files")
    if not isinstance(probe_files, list) or not all(isinstance(p, str) for p in probe_files):
        fail("bench corpus probe_files must be a list of paths")
    for rel in probe_files:
        if not resolve_probe_file(rel).is_file():
            fail(f"workload mismatch: missing probe file {rel}")
    metrics = corpus.get("metrics")
    if not isinstance(metrics, dict):
        fail("bench corpus missing metrics object")
    for required in REQUIRED_METRICS:
        if required not in metrics:
            fail(f"missing required bench metric: {required}")
    for name, spec in metrics.items():
        if name not in FROZEN_THRESHOLDS:
            fail(f"unsupported bench metric {name!r} is not in the frozen performance contract")
        if not isinstance(spec, dict):
            fail(f"bench metric {name!r} config must be an object")
        expected_threshold = FROZEN_THRESHOLDS[name]
        if spec.get("threshold_ratio") != expected_threshold:
            fail(
                f"metric {name} threshold {spec.get('threshold_ratio')!r} differs from frozen {expected_threshold}",
                category="forbidden",
                metric=name,
                threshold=expected_threshold,
            )
        if spec.get("direction") != "max":
            fail(f"metric {name} direction must be 'max'")
        if not isinstance(spec.get("unit"), str) or not spec["unit"]:
            fail(f"metric {name} missing unit")
        probe = spec.get("probe")
        if not isinstance(probe, list) or not probe or not all(isinstance(part, str) for part in probe):
            fail(f"metric {name} missing probe command template")
        joined = " ".join(probe)
        if "{BIN}" not in joined:
            fail(f"workload mismatch: metric {name} probe command lacks {{BIN}} placeholder", metric=name)
        if "{WORKDIR}" not in joined:
            fail(f"workload mismatch: metric {name} probe command lacks {{WORKDIR}} placeholder", metric=name)
        if "{METRIC}" in joined and not any("{METRIC}" in part for part in probe):
            fail(f"metric {name} malformed {{METRIC}} placeholder")
    return corpus


def corpus_hash(corpus: dict) -> str:
    return sha256_text(canonical(corpus))


def probe_file_hashes(corpus: dict) -> dict[str, str]:
    return {rel: sha256_file(resolve_probe_file(rel)) for rel in corpus.get("probe_files", [])}


def ordered_metrics(corpus: dict) -> list[str]:
    return [name for name in METRIC_ORDER if name in corpus["metrics"]]


def template_commands(corpus: dict) -> dict[str, list[str]]:
    commands: dict[str, list[str]] = {}
    for name in ordered_metrics(corpus):
        spec = corpus["metrics"][name]
        rendered = []
        for part in spec["probe"]:
            rendered.append(
                part.replace("{METRIC}", name)
                .replace("{PYTHON}", "{PYTHON}")
                .replace("{ROOT}", "{ROOT}")
            )
        commands[name] = rendered
    return commands


def render_probe(template: list[str], binary: Path, metric: str, workdir: Path) -> list[str]:
    return [
        part.replace("{METRIC}", metric)
        .replace("{PYTHON}", sys.executable)
        .replace("{ROOT}", str(ROOT))
        .replace("{BIN}", str(binary))
        .replace("{WORKDIR}", str(workdir))
        for part in template
    ]


def render_recorded_command(template: list[str], binary: Path, metric: str) -> list[str]:
    return [
        part.replace("{METRIC}", metric)
        .replace("{PYTHON}", sys.executable)
        .replace("{ROOT}", str(ROOT))
        .replace("{BIN}", str(binary))
        .replace("{WORKDIR}", "<WORKDIR>")
        for part in template
    ]


def validate_baseline(corpus: dict, baseline: dict) -> None:
    if baseline.get("schema") != 1:
        fail(f"unsupported baseline schema: {baseline.get('schema')!r}")
    expected_corpus_hash = corpus_hash(corpus)
    if baseline.get("corpus_sha256") != expected_corpus_hash:
        fail(
            "workload mismatch: baseline corpus_sha256 differs from the current bench corpus; re-record baseline"
        )
    if baseline.get("corpus_id") != corpus.get("corpus_id") or baseline.get("corpus_revision") != corpus.get("revision"):
        fail("workload mismatch: baseline corpus_id/revision differs from current bench corpus")
    if baseline.get("runs") != RUNS or baseline.get("warmup") != corpus.get("warmup"):
        fail("workload mismatch: baseline runs/warmup differs from corpus")
    expected_hashes = probe_file_hashes(corpus)
    if baseline.get("probe_sha256") != expected_hashes:
        fail("workload mismatch: probe file hashes differ from baseline; re-record baseline")
    templates = template_commands(corpus)
    if baseline.get("command_templates") != templates:
        fail("workload mismatch: baseline command_templates differ from corpus")
    expected_limits = {name: FROZEN_THRESHOLDS[name] for name in corpus["metrics"]}
    limits = baseline.get("limits")
    if not isinstance(limits, dict):
        fail("baseline missing limits object")
    for name in expected_limits:
        if limits.get(name) != expected_limits[name]:
            fail(
                f"metric {name} baseline limit {limits.get(name)!r} differs from frozen {expected_limits[name]}",
                category="forbidden",
                metric=name,
                threshold=expected_limits[name],
            )
    for name in limits:
        if name not in expected_limits:
            fail(f"workload mismatch: baseline has limit for unknown metric {name!r}")
    commands = baseline.get("commands")
    if not isinstance(commands, dict):
        fail("baseline missing commands object")
    metrics = baseline.get("metrics")
    if not isinstance(metrics, dict):
        fail("baseline missing metrics object")
    for required in REQUIRED_METRICS:
        if required not in metrics:
            fail(f"missing required baseline metric: {required}")
    for name in corpus["metrics"]:
        if name not in commands:
            fail(f"workload mismatch: baseline missing command for metric {name}")
        if name not in metrics:
            fail(f"missing baseline metric: {name}")
        record = metrics[name]
        if not isinstance(record, dict):
            fail(f"invalid baseline metric record for {name}")
        raw = record.get("raw")
        if not isinstance(raw, list) or len(raw) != RUNS or not all(isinstance(v, (int, float)) for v in raw):
            fail(f"missing median-of-five raw values for baseline metric {name}")
        median = record.get("median")
        if not isinstance(median, (int, float)):
            fail(f"missing median value for baseline metric {name}")
        if abs(float(median) - float(statistics.median(raw))) > 1e-6:
            fail(f"baseline metric {name} median does not match its raw runs")
        if not isinstance(record.get("checksum"), str) or not record["checksum"]:
            fail(f"baseline metric {name} missing checksum")
        if record.get("unit") != corpus["metrics"][name]["unit"]:
            fail(f"workload mismatch: unit mismatch for baseline metric {name}")


def parse_probe_output(stdout: str, stderr: str, metric: str, returncode: int) -> dict:
    if returncode != 0:
        fail(
            f"probe for metric {metric} exited {returncode}: {stderr.strip()[:300]}",
            metric=metric,
        )
    lines = [line for line in stdout.splitlines() if line.strip()]
    if not lines:
        fail(f"probe for metric {metric} emitted no JSON result", metric=metric)
    try:
        result = json.loads(lines[-1])
    except json.JSONDecodeError as exc:
        fail(f"probe for metric {metric} emitted invalid JSON: {exc}", metric=metric)
    if not isinstance(result, dict):
        fail(f"probe for metric {metric} result is not an object", metric=metric)
    if result.get("metric") != metric:
        fail(f"probe result metric mismatch: expected {metric!r}, got {result.get('metric')!r}", metric=metric)
    value = result.get("value")
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        fail(f"probe for metric {metric} returned non-numeric value {value!r}", metric=metric)
    checksum = result.get("checksum")
    if not isinstance(checksum, str) or len(checksum) < 8:
        fail(f"probe for metric {metric} returned invalid checksum", metric=metric)
    if "command" in result and not isinstance(result["command"], list):
        fail(f"probe for metric {metric} returned invalid command field", metric=metric)
    return result


def invoke_probe(corpus: dict, metric: str, binary: Path, workdir_root: Path, tag: str, index: int) -> dict:
    spec = corpus["metrics"][metric]
    workdir = workdir_root / f"{tag}-{metric.replace(' ', '_').replace('/', '_')}-{index}"
    workdir.mkdir(parents=True, exist_ok=True)
    command = render_probe(spec["probe"], binary, metric, workdir)
    try:
        proc = subprocess.run(
            command,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=120,
        )
    except subprocess.TimeoutExpired:
        fail(f"probe for metric {metric} timed out", metric=metric)
    return parse_probe_output(proc.stdout, proc.stderr, metric, proc.returncode)


def measure_target(corpus: dict, metric: str, binary: Path, workdir_root: Path, tag: str) -> dict:
    runs = int(corpus["runs"])
    warmup = int(corpus["warmup"])
    values: list[float] = []
    checksums: list[str] = []
    for index in range(warmup + runs):
        result = invoke_probe(corpus, metric, binary, workdir_root, tag, index)
        if index >= warmup:
            values.append(float(result["value"]))
            checksums.append(result["checksum"])
    unique_checksums = sorted(set(checksums))
    if len(unique_checksums) != 1:
        fail(
            f"non-deterministic checksums for metric {metric}: {unique_checksums[:3]}",
            metric=metric,
            detail="probe checksum changed between runs",
        )
    raw = sorted(values)
    median = float(statistics.median(raw))
    return {
        "metric": metric,
        "median": median,
        "raw": values,
        "sorted_raw": raw,
        "checksum": checksums[0],
        "unit": corpus["metrics"][metric]["unit"],
        "runs": runs,
        "warmup": warmup,
    }


def cmd_record(corpus_path: Path, baseline_path: Path, reference: Path | None) -> int:
    corpus = load_corpus(corpus_path)
    if reference is None:
        manifest = load_json(DEFAULT_MANIFEST, "oracle manifest")
        reference = Path(manifest["oracle"]["pi_bin"])
    reference = reference.resolve()
    if not reference.is_file():
        fail(f"missing reference binary: {reference}")
    if not os.access(reference, os.X_OK):
        fail(f"reference binary is not executable: {reference}")
    workdir_root = Path(tempfile.mkdtemp(prefix="bench-record-"))
    try:
        metrics: dict[str, Any] = {}
        commands: dict[str, list[str]] = {}
        for metric in ordered_metrics(corpus):
            measured = measure_target(corpus, metric, reference, workdir_root, "reference")
            metrics[metric] = {
                "median": measured["median"],
                "unit": measured["unit"],
                "raw": measured["raw"],
                "checksum": measured["checksum"],
                "runs": RUNS,
                "warmup": corpus["warmup"],
                "threshold_ratio": FROZEN_THRESHOLDS[metric],
            }
            commands[metric] = render_recorded_command(corpus["metrics"][metric]["probe"], reference, metric)
        baseline = {
            "schema": 1,
            "corpus_id": corpus["corpus_id"],
            "corpus_revision": corpus["revision"],
            "corpus_sha256": corpus_hash(corpus),
            "runs": RUNS,
            "warmup": corpus["warmup"],
            "host": host_info(),
            "reference_bin": str(reference),
            "limits": {name: FROZEN_THRESHOLDS[name] for name in corpus["metrics"]},
            "commands": commands,
            "command_templates": template_commands(corpus),
            "probe_sha256": probe_file_hashes(corpus),
            "metrics": metrics,
        }
    finally:
        shutil.rmtree(workdir_root, ignore_errors=True)
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_text(json.dumps(baseline, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"bench baseline recorded: {len(metrics)} metrics, runs={RUNS}, warmup={corpus['warmup']}, "
        f"reference={reference} -> {baseline_path}"
    )
    return 0


def cmd_validate(corpus_path: Path, baseline_path: Path) -> int:
    corpus = load_corpus(corpus_path)
    baseline = load_json(baseline_path, "bench baseline")
    validate_baseline(corpus, baseline)
    print(
        f"bench baseline OK: {len(corpus['metrics'])} metrics, runs={RUNS}, warmup={corpus['warmup']}, "
        f"corpus {corpus['corpus_id']} rev {corpus['revision']}"
    )
    return 0


def write_report(path: Path | None, report: dict) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def cmd_gate(
    corpus_path: Path,
    baseline_path: Path,
    reference: Path | None,
    candidate: Path,
    planted_slow: bool,
    report_path: Path | None,
) -> int:
    corpus = load_corpus(corpus_path)
    baseline = load_json(baseline_path, "bench baseline")
    validate_baseline(corpus, baseline)
    if reference is None:
        manifest = load_json(DEFAULT_MANIFEST, "oracle manifest")
        reference = Path(manifest["oracle"]["pi_bin"])
    reference = reference.resolve()
    candidate = candidate.resolve()
    for label, path in (("reference", reference), ("candidate", candidate)):
        if not path.is_file():
            fail(f"missing {label} binary: {path}")
        if not os.access(path, os.X_OK):
            fail(f"{label} binary is not executable: {path}")
    temp_root = Path(tempfile.mkdtemp(prefix="bench-gate-"))
    actual_candidate = candidate
    if planted_slow:
        wrapper = temp_root / "planted-slow-candidate"
        wrapper.write_text(
            f"#!{sys.executable}\n"
            "import os, sys, time\n"
            f"time.sleep({PLANTED_SLOW_DELAY_SECONDS})\n"
            f"target = {str(candidate)!r}\n"
            "os.execv(target, [target, *sys.argv[1:]])\n",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        actual_candidate = wrapper
    report: dict[str, Any] = {
        "schema": 1,
        "result": "fail",
        "corpus_id": corpus["corpus_id"],
        "corpus_revision": corpus["revision"],
        "corpus_sha256": baseline["corpus_sha256"],
        "runs": RUNS,
        "warmup": corpus["warmup"],
        "host": host_info(),
        "planted_slow": planted_slow,
        "reference_bin": str(reference),
        "candidate_bin": str(candidate),
        "limits": baseline["limits"],
        "metrics": {},
        "failure": None,
    }
    try:
        for metric in ordered_metrics(corpus):
            threshold = FROZEN_THRESHOLDS[metric]
            ref = measure_target(corpus, metric, reference, temp_root, "reference")
            cand = measure_target(corpus, metric, actual_candidate, temp_root, "candidate")
            baseline_metric = baseline["metrics"][metric]
            expected_checksum = baseline_metric["checksum"]
            unit = corpus["metrics"][metric]["unit"]
            entry = {
                "reference_median": ref["median"],
                "reference_raw": ref["raw"],
                "reference_checksum": ref["checksum"],
                "candidate_median": cand["median"],
                "candidate_raw": cand["raw"],
                "candidate_checksum": cand["checksum"],
                "baseline_median": baseline_metric["median"],
                "threshold_ratio": threshold,
                "limit": threshold * ref["median"],
                "unit": unit,
                "status": "pass",
            }
            if ref["checksum"] != expected_checksum:
                entry["status"] = "fail"
                report["metrics"][metric] = entry
                report["failure"] = {
                    "metric": metric,
                    "category": "checksum",
                    "threshold": threshold,
                    "detail": f"reference checksum {ref['checksum']} differs from baseline {expected_checksum}",
                }
                write_report(report_path, report)
                fail(
                    f"reference checksum mismatch for metric {metric}: {ref['checksum']} != baseline {expected_checksum}",
                    category="threshold",
                    metric=metric,
                    threshold=threshold,
                    detail=f"reference checksum mismatch (expected {expected_checksum}, got {ref['checksum']})",
                )
            if cand["checksum"] != ref["checksum"]:
                entry["status"] = "fail"
                report["metrics"][metric] = entry
                report["failure"] = {
                    "metric": metric,
                    "category": "checksum",
                    "threshold": threshold,
                    "detail": f"candidate checksum {cand['checksum']} differs from reference {ref['checksum']}",
                }
                write_report(report_path, report)
                fail(
                    f"checksum mismatch for metric {metric}",
                    category="threshold",
                    metric=metric,
                    threshold=threshold,
                    detail=(
                        f"candidate checksum mismatch: expected {ref['checksum']}, got {cand['checksum']}; "
                        f"threshold={threshold}x reference; reference_median={ref['median']}{unit}"
                    ),
                )
            if cand["median"] > threshold * ref["median"]:
                entry["status"] = "fail"
                report["metrics"][metric] = entry
                report["failure"] = {
                    "metric": metric,
                    "category": "threshold",
                    "threshold": threshold,
                    "detail": (
                        f"candidate median {cand['median']} {unit} exceeds limit "
                        f"{threshold * ref['median']} {unit} ({threshold}x reference median {ref['median']} {unit})"
                    ),
                }
                write_report(report_path, report)
                fail(
                    f"metric {metric} exceeded threshold",
                    category="threshold",
                    metric=metric,
                    threshold=threshold,
                    detail=(
                        f"candidate_median={cand['median']}{unit} > limit={threshold * ref['median']}{unit} "
                        f"({threshold}x reference_median={ref['median']}{unit})"
                    ),
                )
            report["metrics"][metric] = entry
        if planted_slow:
            report["failure"] = {
                "metric": "",
                "category": "forbidden",
                "threshold": None,
                "detail": "planted-slow candidate exited 0",
            }
            write_report(report_path, report)
            fail(
                "planted-slow candidate passed all thresholds",
                category="forbidden",
            )
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)
    report["result"] = "pass"
    write_report(report_path, report)
    summarized = ", ".join(
        f"{name} {entry['candidate_median']}/{entry['limit']:.3f}{entry['unit']}"
        for name, entry in report["metrics"].items()
    )
    print(
        f"bench gate PASS: {len(report['metrics'])} metrics within thresholds "
        f"(runs={RUNS}, warmup={corpus['warmup']}); {summarized}"
    )
    return 0


def cmd_selftest() -> int:
    if not BENCH_TESTS.is_file():
        fail(f"missing bench self-test: {BENCH_TESTS}")
    proc = subprocess.run([sys.executable, str(BENCH_TESTS)])
    return proc.returncode


def parse_args(argv: list[str]) -> argparse.Namespace:
    if argv and argv[0] == "selftest":
        return argparse.Namespace(
            command="selftest",
            selftest=False,
            corpus=str(DEFAULT_CORPUS),
            baseline=str(DEFAULT_BASELINE),
            reference=None,
            candidate=None,
            planted_slow=False,
            report=None,
        )
    if argv and argv[0] in ("record", "record-baseline", "validate", "validate-baseline", "gate", "check"):
        command = argv[0]
        argv = argv[1:]
    else:
        command = "gate" if any(a in ("--candidate", "--reference", "--planted-slow") for a in argv) else "validate"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", default=str(DEFAULT_CORPUS), help="bench corpus JSON path")
    parser.add_argument("--baseline", default=str(DEFAULT_BASELINE), help="bench baseline JSON path")
    parser.add_argument("--reference", help="reference executable (defaults to frozen oracle pi)")
    parser.add_argument("--candidate", help="candidate executable for gate mode")
    parser.add_argument("--planted-slow", action="store_true", help="plant a slowdown and require exit 2")
    parser.add_argument("--report", help="write machine-readable gate report JSON")
    parser.add_argument("--selftest", action="store_true", help="run bench gate self-tests")
    args = parser.parse_args(argv)
    args.command = command
    return args


def main() -> int:
    args = parse_args(sys.argv[1:])
    if args.selftest or args.command == "selftest":
        return cmd_selftest()
    if args.report and not args.candidate and args.command != "gate":
        fail("--report requires gate mode with --candidate")
    corpus_path = Path(args.corpus).resolve()
    baseline_path = Path(args.baseline).resolve()
    if args.command in ("record", "record-baseline"):
        return cmd_record(corpus_path, baseline_path, Path(args.reference).resolve() if args.reference else None)
    if args.command in ("validate", "validate-baseline"):
        return cmd_validate(corpus_path, baseline_path)
    if not args.candidate:
        fail("gate mode requires --candidate")
    return cmd_gate(
        corpus_path,
        baseline_path,
        Path(args.reference).resolve() if args.reference else None,
        Path(args.candidate).resolve(),
        args.planted_slow,
        Path(args.report).resolve() if args.report else None,
    )


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BenchError as exc:
        print_error(exc)
        sys.exit(2)
