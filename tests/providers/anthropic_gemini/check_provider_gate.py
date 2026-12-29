#!/usr/bin/env python3
"""Gate for task 12 Anthropic and Gemini provider fixtures, goldens and source integrity.

Exits 0 when the recorded provider fixture and reference goldens match their
manifests, oracle provider fixtures are untouched, and the Blood Anthropic and Gemini
transport modules decode the real protocol without fixture shortcuts. Exits 2 with a
diagnostic on drift, tampering, missing protocol surface, forbidden shortcuts,
or fixture-check mismatches.
"""

from __future__ import annotations

import contextlib
import glob
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

GOLDEN_DIR = "tests/providers/anthropic_gemini/golden"
FIXTURES_DIR = "tests/providers/anthropic_gemini/fixtures"
SOURCE_FILES = [
    "src/providers/anthropic.blood",
    "src/providers/gemini.blood",
]

FORBIDDEN_SOURCE_TOKENS = [
    "tests/providers",
    "fixtures/",
    "golden/",
    "mock_provider",
    "scenarios.json",
    "capture_reference",
    "__MOCK_MARKER__",
    "fixture-key",
    "trace-anth-001",
    "trace-gem-001",
    "fixture-key",
    "anthropic_text_image",
    "anthropic_thinking_tools",
    "anthropic_redacted_thinking_max_tokens",
    "anthropic_history_tool_result_image",
    "anthropic_error_http_401",
    "anthropic_error_stream_event",
    "anthropic_truncated_stream",
    "anthropic_missing_stop_reason",
    "anthropic_stop_refusal",
    "anthropic_malformed_tool_json",
    "gemini_text_image",
    "gemini_thinking_tools",
    "gemini_history_tool_result_image",
    "gemini3_history_multimodal_tool_result",
    "gemini_max_tokens_stop",
    "gemini_error_http_429",
    "gemini_prompt_blocked",
    "gemini_missing_finish_reason",
    "gemini_safety_finish_reason",
    "Search project documentation.",
    "Search docs and open the README.",
    "Spec looks consistent.",
    "resp_gem_history",
    "msg_anth_tools",
    "bloodpi.core.fs",
    "std.sys.command",
    "std.sys.spawn",
]

REQUIRED_SOURCE_MARKERS = {
    "src/providers/anthropic.blood": [
        "/v1/messages",
        "bloodpi.core.sse.feed_bytes",
        "bloodpi.core.tls.connect",
        "bloodpi.core.http.send_request",
        "map_anthropic_stop_reason",
        "cache_control",
        "content_block_delta",
    ],
    "src/providers/gemini.blood": [
        "streamGenerateContent",
        "bloodpi.core.sse.feed_bytes",
        "bloodpi.core.tls.connect",
        "bloodpi.core.http.send_request",
        "map_gemini_stop_reason",
        "rewrite_const_as_enum",
        "functionCall",
    ],
}

EXPECTED_ANTHROPIC_SCENARIOS = 10
EXPECTED_GEMINI_SCENARIOS = 9


def fail(message: str) -> "NoReturn":
    print(f"forbidden shortcut: {message}", file=sys.stderr)
    raise SystemExit(2)


def fixture_fail(message: str) -> "NoReturn":
    print(f"fixture check failed: {message}", file=sys.stderr)
    raise SystemExit(2)


def canonical_pretty(value: object) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def check_oracle_provider_fixture(root: Path) -> None:
    index_path = root / "oracle" / "corpus" / "index.json"
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"cannot read oracle corpus index: {exc}")
    providers = [
        item
        for item in index.get("fixtures", [])
        if item.get("category") == "providers" or str(item.get("id", "")).startswith("providers/")
    ]
    if not providers:
        fail("oracle corpus index has no provider fixtures")
    for fixture in providers:
        rel = str(fixture.get("path", ""))
        path = root / "oracle" / "corpus" / rel
        if not path.is_file():
            fail(f"oracle provider fixture missing: {rel}")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != fixture.get("sha256"):
            fail(f"oracle provider fixture modified: {rel}")


def read_manifest(manifest_path: Path, label: str) -> dict[str, str]:
    if not manifest_path.is_file():
        fail(f"{label} manifest missing")
    entries: dict[str, str] = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2:
            fail(f"{label} manifest malformed: {line}")
        digest, name = parts
        entries[name] = digest
    return entries


def check_manifest_tree(base: Path, label: str, *, pretty_json: bool) -> None:
    manifest_path = base / "MANIFEST.sha256"
    entries = read_manifest(manifest_path, label)
    actual_files = sorted(
        p.relative_to(base).as_posix()
        for p in base.rglob("*")
        if p.is_file() and p != manifest_path
    )
    if sorted(entries) != actual_files:
        fail(f"{label} file set differs from manifest: {actual_files}")
    for name in actual_files:
        data = (base / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != entries[name]:
            fail(f"{label} fixture modified: {name}")
        if pretty_json and name.endswith(".json"):
            try:
                value = json.loads(data.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                fail(f"{label} JSON invalid in {name}: {exc}")
            if canonical_pretty(value) != data.decode("utf-8"):
                fail(f"{label} JSON is normalized or not canonical: {name}")


def load_json_file(path: Path, label: str) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"cannot parse {label}: {exc}")


def check_scenario_matrix(root: Path) -> None:
    scenarios_path = root / FIXTURES_DIR / "scenarios.json"
    scenarios = load_json_file(scenarios_path, "scenario fixtures")
    if not isinstance(scenarios, list) or not scenarios:
        fail("scenario fixtures must be a non-empty list")
    names: list[str] = []
    anthropic_count = 0
    gemini_count = 0
    for scenario in scenarios:
        if not isinstance(scenario, dict):
            fail("scenario fixture entry is not an object")
        name = scenario.get("name")
        api = scenario.get("api")
        if not isinstance(name, str) or not name:
            fail("scenario fixture missing name")
        if api == "anthropic":
            anthropic_count += 1
            suffix = "/v1/messages"
        elif api == "gemini":
            gemini_count += 1
            suffix = ":streamGenerateContent?alt=sse"
        else:
            fail(f"scenario {name} has unknown api {api!r}")
        names.append(name)

        golden_path = root / GOLDEN_DIR / f"{name}.json"
        if not golden_path.is_file():
            fail(f"golden fixture missing for scenario {name}")
        golden = load_json_file(golden_path, f"golden {name}")
        if not isinstance(golden, dict):
            fail(f"golden {name} is not an object")
        request = golden.get("request")
        events = golden.get("events")
        if not isinstance(request, dict):
            fail(f"golden {name} missing request object")
        if request.get("method") != "POST":
            fail(f"golden {name} request method is not POST")
        path = request.get("path")
        path_ok = isinstance(path, str) and (path.startswith(suffix) if api == "anthropic" else path.endswith(suffix))
        if not path_ok:
            fail(f"golden {name} request path does not match {suffix}")
        if not isinstance(request.get("headers"), dict) or not isinstance(request.get("body"), dict):
            fail(f"golden {name} request headers/body must be objects")
        if not isinstance(events, list) or not events:
            fail(f"golden {name} events must be a non-empty list")
        last_type = events[-1].get("type") if isinstance(events[-1], dict) else None
        if last_type not in ("done", "error"):
            fail(f"golden {name} final event must be done or error")
    if len(set(names)) != len(names):
        fail("scenario names must be unique")
    if anthropic_count != EXPECTED_ANTHROPIC_SCENARIOS:
        fail(f"expected {EXPECTED_ANTHROPIC_SCENARIOS} anthropic scenarios, found {anthropic_count}")
    if gemini_count != EXPECTED_GEMINI_SCENARIOS:
        fail(f"expected {EXPECTED_GEMINI_SCENARIOS} gemini scenarios, found {gemini_count}")

    golden_names = sorted(
        p.stem for p in (root / GOLDEN_DIR).glob("*.json") if p.name != "MANIFEST.sha256"
    )
    if sorted(names) != golden_names:
        fail(f"golden file set differs from scenarios: {golden_names}")


def check_sources(root: Path) -> None:
    for rel in SOURCE_FILES:
        path = root / rel
        if not path.is_file():
            fail(f"required provider module missing: {rel}")
        text = path.read_text(encoding="utf-8")
        for token in FORBIDDEN_SOURCE_TOKENS:
            if token in text:
                fail(f"{rel} hardcodes fixture data or replays fixtures via {token!r} instead of decoding the protocol")
        for marker in REQUIRED_SOURCE_MARKERS.get(rel, []):
            if marker not in text:
                fail(f"{rel} missing real protocol surface {marker!r}")


def run_checks(root: Path) -> None:
    check_oracle_provider_fixture(root)
    check_manifest_tree(root / GOLDEN_DIR, "golden", pretty_json=True)
    check_manifest_tree(root / FIXTURES_DIR, "scenario", pretty_json=True)
    check_scenario_matrix(root)
    check_sources(root)


def brief(value: object, limit: int = 120) -> str:
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if len(text) > limit:
        text = text[: limit - 3] + "..."
    return text


def first_diff(actual: object, expected: object, path: str) -> str | None:
    if isinstance(actual, bool) or isinstance(expected, bool):
        if type(actual) is not type(expected) or actual != expected:
            return f"{path}: actual={brief(actual)} expected={brief(expected)}"
        return None
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        if actual != expected:
            return f"{path}: actual={brief(actual)} expected={brief(expected)}"
        return None
    if isinstance(actual, str) and isinstance(expected, str):
        if actual != expected:
            return f"{path}: actual={brief(actual)} expected={brief(expected)}"
        return None
    if actual is None or expected is None:
        if actual is not expected:
            return f"{path}: actual={brief(actual)} expected={brief(expected)}"
        return None
    if isinstance(actual, list) and isinstance(expected, list):
        if len(actual) != len(expected):
            return f"{path}.length: actual={len(actual)} expected={len(expected)}"
        for index, (left, right) in enumerate(zip(actual, expected)):
            diff = first_diff(left, right, f"{path}[{index}]")
            if diff is not None:
                return diff
        return None
    if isinstance(actual, dict) and isinstance(expected, dict):
        keys = sorted(set(actual) | set(expected))
        for key in keys:
            if key not in actual:
                return f"{path}.{key}: missing field (expected={brief(expected[key])})"
            if key not in expected:
                return f"{path}.{key}: unexpected field (actual={brief(actual[key])})"
            diff = first_diff(actual[key], expected[key], f"{path}.{key}")
            if diff is not None:
                return diff
        return None
    if type(actual) is not type(expected) or actual != expected:
        return f"{path}: actual={brief(actual)} expected={brief(expected)}"
    return None


def check_fixtures(root: Path) -> None:
    run_checks(root)
    for stale in glob.glob("/tmp/bloodpi-anthgem-actual-*.json"):
        try:
            os.unlink(stale)
        except OSError:
            pass
    env = dict(os.environ)
    env.update(
        {
            "BLOOD_DB": str(root / ".blood" / "db"),
            "BLOOD_OBJ_CACHE": "off",
            "BLOOD_OFFLINE": "1",
            "BLOOD_TOOLCHAIN": "local",
            "HOME": str(root / ".blood" / "home"),
            "TMPDIR": str(root / ".blood" / "tmp"),
        }
    )
    for key in ("BLOOD_PKG_CACHE", "BLOOD_CACHE_DIR", "XDG_CACHE_HOME"):
        env.pop(key, None)
    blood_bin = env.get("BLOOD_BIN", "blood-0.0.26")
    if shutil.which(blood_bin) is None and not Path(blood_bin).is_file():
        fail(f"missing offline Blood compiler: {blood_bin}")
    for sub in ("db", "home", "tmp"):
        (root / ".blood" / sub).mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [blood_bin, "--db", str(root / ".blood" / "db"), "--frozen", "test", "-k", "anthropic_gemini"],
        cwd=str(root),
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    scenarios = json.loads((root / FIXTURES_DIR / "scenarios.json").read_text(encoding="utf-8"))
    problems: list[str] = []
    for scenario in scenarios:
        name = scenario["name"]
        log_path = Path(f"/tmp/bloodpi-anthgem-{name}.log")
        if not log_path.is_file():
            problems.append(f"{name}: mock wire log missing")
            continue
        try:
            log = json.loads(log_path.read_text(encoding="utf-8"))
        except Exception as exc:
            problems.append(f"{name}: mock wire log invalid: {exc}")
            continue
        if not log.get("ok"):
            problems.append(f"{name}: wire mismatch: {log.get('mismatch') or 'unknown'}")
            continue
        actual_path = Path(f"/tmp/bloodpi-anthgem-actual-{name}.json")
        golden_path = root / GOLDEN_DIR / f"{name}.json"
        if not actual_path.is_file():
            problems.append(f"{name}: actual event artifact missing")
            continue
        try:
            actual = json.loads(actual_path.read_text(encoding="utf-8"))
        except Exception as exc:
            problems.append(f"{name}: actual event artifact invalid: {exc}")
            continue
        golden = json.loads(golden_path.read_text(encoding="utf-8"))
        diff = first_diff(actual, golden.get("events"), "events")
        if diff is not None:
            problems.append(f"{name}: event mismatch at {diff}")
    if proc.returncode != 0 or problems:
        detail = problems[0] if problems else ""
        if not detail:
            output_lines = [line for line in (proc.stdout + "\n" + proc.stderr).splitlines() if line.strip()]
            detail = output_lines[-1] if output_lines else f"blood test exited {proc.returncode}"
        fixture_fail(f"{detail} (blood test exit {proc.returncode})")
    print(f"provider fixture check OK: {len(scenarios)} scenarios matched golden wire and events")


# ---------------------------------------------------------------------------
# Selftest

def _write_manifest(base: Path) -> None:
    lines = []
    for path in sorted(base.iterdir(), key=lambda item: item.name):
        if path.name == "MANIFEST.sha256" or not path.is_file():
            continue
        lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
    (base / "MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical_pretty(value), encoding="utf-8")


def _write_synthetic(root: Path) -> None:
    src = root / "src" / "providers"
    src.mkdir(parents=True)
    for rel, markers in REQUIRED_SOURCE_MARKERS.items():
        name = Path(rel).name
        (src / name).write_text(
            "namespace synthetic\n" + "\n".join(f"// {marker}" for marker in markers) + "\n",
            encoding="utf-8",
        )
    oracle = root / "oracle" / "corpus"
    fixture_path = oracle / "fixtures" / "providers" / "openai-completions.json"
    fixture_path.parent.mkdir(parents=True)
    fixture_bytes = b'{"id":"providers/openai-completions"}'
    fixture_path.write_bytes(fixture_bytes)
    index = {
        "fixtures": [
            {
                "path": "fixtures/providers/openai-completions.json",
                "category": "providers",
                "sha256": hashlib.sha256(fixture_bytes).hexdigest(),
            }
        ]
    }
    _write_json(oracle / "index.json", index)

    scenarios: list[dict[str, object]] = []
    goldens: dict[str, dict[str, object]] = {}
    for i in range(EXPECTED_ANTHROPIC_SCENARIOS):
        name = f"anthropic_{i}"
        scenarios.append({"name": name, "api": "anthropic"})
        goldens[name] = {
            "request": {
                "method": "POST",
                "path": "/v1/messages?beta=true",
                "headers": {},
                "body": {},
            },
            "events": [{"type": "done"}],
        }
    for i in range(EXPECTED_GEMINI_SCENARIOS):
        name = f"gemini_{i}"
        scenarios.append({"name": name, "api": "gemini"})
        goldens[name] = {
            "request": {
                "method": "POST",
                "path": "/v1beta/models/test:streamGenerateContent?alt=sse",
                "headers": {},
                "body": {},
            },
            "events": [{"type": "done"}],
        }
    fixtures = root / FIXTURES_DIR
    fixtures.mkdir(parents=True)
    _write_json(fixtures / "scenarios.json", scenarios)
    _write_manifest(fixtures)
    golden = root / GOLDEN_DIR
    golden.mkdir(parents=True)
    for name, value in goldens.items():
        _write_json(golden / f"{name}.json", value)
    _write_manifest(golden)


def _expect_forbidden(root: Path, needle: str) -> None:
    stderr = io.StringIO()
    try:
        with contextlib.redirect_stderr(stderr):
            run_checks(root)
    except SystemExit as exc:
        if exc.code != 2:
            raise AssertionError(f"expected exit 2, got {exc.code}")
    else:
        raise AssertionError("mutated provider fixture was not rejected")
    message = stderr.getvalue()
    if needle not in message or "forbidden shortcut" not in message:
        raise AssertionError(f"expected forbidden shortcut containing {needle!r}, got {message!r}")


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write_synthetic(root)
        run_checks(root)

        golden = root / GOLDEN_DIR / "anthropic_0.json"
        golden_original = golden.read_text(encoding="utf-8")
        manifest = root / GOLDEN_DIR / "MANIFEST.sha256"
        manifest_original = manifest.read_text(encoding="utf-8")
        value = json.loads(golden_original)
        value["events"][0]["type"] = "error"
        normalized = json.dumps(value, separators=(",", ":"), ensure_ascii=False) + "\n"
        golden.write_text(normalized, encoding="utf-8")
        manifest.write_text(
            manifest_original.replace(
                hashlib.sha256(golden_original.encode()).hexdigest(),
                hashlib.sha256(normalized.encode()).hexdigest(),
            ),
            encoding="utf-8",
        )
        _expect_forbidden(root, "golden JSON is normalized or not canonical")
        golden.write_text(golden_original, encoding="utf-8")
        manifest.write_text(manifest_original, encoding="utf-8")

        extra = root / GOLDEN_DIR / "extra.json"
        extra.write_text("{}\n", encoding="utf-8")
        _expect_forbidden(root, "golden file set differs from manifest")
        extra.unlink()

        golden.write_text(golden_original.replace('"done"', '"error"'), encoding="utf-8")
        _expect_forbidden(root, "golden fixture modified")
        golden.write_text(golden_original, encoding="utf-8")

        fixture = root / FIXTURES_DIR / "scenarios.json"
        fixture_original = fixture.read_text(encoding="utf-8")
        fixture.write_text(fixture_original + "\n", encoding="utf-8")
        _expect_forbidden(root, "scenario fixture modified")
        fixture.write_text(fixture_original, encoding="utf-8")

        oracle_fixture = root / "oracle" / "corpus" / "fixtures" / "providers" / "openai-completions.json"
        oracle_original = oracle_fixture.read_bytes()
        oracle_fixture.write_bytes(oracle_original + b" ")
        _expect_forbidden(root, "oracle provider fixture modified")
        oracle_fixture.write_bytes(oracle_original)

        source = root / "src" / "providers" / "anthropic.blood"
        source_original = source.read_text(encoding="utf-8")
        source.write_text(source_original + '// fixture-key\n', encoding="utf-8")
        _expect_forbidden(root, "hardcodes fixture data")
        source.write_text(source_original, encoding="utf-8")

        gemini = root / "src" / "providers" / "gemini.blood"
        gemini_original = gemini.read_text(encoding="utf-8")
        gemini.write_text(gemini_original.replace("streamGenerateContent", "other"), encoding="utf-8")
        _expect_forbidden(root, "missing real protocol surface")
        gemini.write_text(gemini_original, encoding="utf-8")

        source.unlink()
        _expect_forbidden(root, "required provider module missing")
        source.write_text(source_original, encoding="utf-8")

        run_checks(root)
    print("provider gate selftest OK")
    return 0


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "--selftest":
        return selftest()
    if len(sys.argv) == 2 and sys.argv[1] == "--check-fixtures":
        check_fixtures(ROOT)
        return 0
    if len(sys.argv) != 1:
        fail("usage: check_provider_gate.py [--selftest|--check-fixtures]")
    run_checks(ROOT)
    print("provider gate OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
