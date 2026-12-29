#!/usr/bin/env python3
"""Gate for task 14 built-in tool parity and safety.

Exits 0 when fixtures/goldens match their manifests and the frozen oracle
tools fixture, Blood executes all 75 tool cases through the real built-in
implementations on real workspaces, and results, content blocks, truncation
markers, image blocks, exit codes, error texts, full-output artifacts and
post-run workspace state match the Pi 1.12.0 reference goldens. Exits 2 on
drift, tampering, missing behavior, target mutation or forbidden shortcut.
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import stat as stat_mod
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURES_DIR = "tests/tools/fixtures"
GOLDEN_DIR = "tests/tools/golden"
SOURCE_DIR = "src/tools"
REF_ROOT = Path("/tmp/bloodpi-tools-reference")
REQUEST_PATH = Path("/tmp/bloodpi-tools-request.json")
OUTPUT_PATH = Path("/tmp/bloodpi-tools-actual.json")
EXPECTED_CASES = 75

FORBIDDEN_SOURCE_TOKENS = [
    "tests/tools",
    "tests/agent",
    "fixtures/",
    "golden/",
    "capture_reference",
    "tools_golden",
    "cases.json",
    "BLOODPI_TOOLS_REQUEST",
    "BLOODPI_TOOLS_OUTPUT",
    "pi-bash-",
    "bloodpi-tools-reference",
]

REQUIRED_SOURCE_MARKERS = {
    "bash.blood": [
        "std.sys.spawn_io",
        "find_shell",
        "MergeStdout",
        "timeout_ns",
        "abort_ns",
        "truncate_tail",
        "write_temp_log",
        "STRUCTURED_OUTPUT_MAX_BYTES",
        "fullOutputPath",
        "Command timed out after",
        "Command exited with code",
    ],
    "read.blood": [
        "read_candidates",
        "find_file_check",
        "detect_mime",
        "convert_bmp_to_png",
        "truncate_head",
        "4100",
        "offset",
        "limit",
        "Offset ",
    ],
    "edit.blood": [
        "apply_edits",
        "normalize_for_fuzzy",
        "count_occurrences",
        "fuzzy_find",
        "write_text_file",
        "firstChangedLine",
        "patch",
    ],
    "write.blood": ["resolve_to_cwd", "write_text_file", "Successfully wrote to"],
    "grep.blood": [
        "--sort",
        "--json",
        "--line-number",
        "GREP_LINE",
        "matchLimitReached",
        "linesTruncated",
    ],
    "find.blood": [
        "--hidden",
        "--glob",
        "--max-results",
        "resultLimitReached",
        "is_inside_git_repo",
    ],
    "ls.blood": ["entryLimitReached", "entries limit reached", "lower_ascii", "truncate_head"],
    "truncate.blood": [
        "DEFAULT_MAX_LINES",
        "DEFAULT_MAX_BYTES",
        "GREP_MAX_LINE_LENGTH",
        "2000",
        "50 * 1024",
        "500",
        "truncate_head",
        "truncate_tail",
    ],
    "image.blood": ["detect_mime", "convert_bmp_to_png", "is_bmp", "is_png"],
    "paths.blood": [
        "read_candidates",
        "find_file_check",
        "lookup_exists",
        "lookup_local",
        "normalize_posix",
    ],
    "io.blood": ["AtomicFile", "write_text_file", "write_bytes_file", "write_temp_log"],
    "diff.blood": ["compute", "patch", "first_changed"],
    "types.blood": ["ToolResult", "text_block", "image_block", "result_to_value"],
    "registry.blood": [
        "execute_control",
        "bash",
        "read",
        "edit",
        "write",
        "grep",
        "find",
        "ls",
    ],
}


def fail(message: str) -> None:
    print(f"forbidden shortcut: {message}", file=sys.stderr)
    raise SystemExit(2)


def fixture_fail(message: str) -> None:
    print(f"fixture check failed: {message}", file=sys.stderr)
    raise SystemExit(2)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_pretty(value: object) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def check_manifest(base: Path, label: str, *, pretty_json: bool) -> None:
    manifest_path = base / "MANIFEST.sha256"
    if not manifest_path.is_file():
        fail(f"{label} manifest missing")
    entries: dict[str, str] = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2:
            fail(f"{label} manifest malformed: {line}")
        entries[parts[1]] = parts[0]
    actual_files = sorted(
        p.relative_to(base).as_posix()
        for p in base.rglob("*")
        if p.is_file() and p != manifest_path
    )
    if sorted(entries) != actual_files:
        fail(f"{label} file set differs from manifest: {actual_files}")
    for name in actual_files:
        data = (base / name).read_bytes()
        if sha256_bytes(data) != entries[name]:
            fail(f"{label} fixture modified: {name}")
        if pretty_json and name.endswith(".json"):
            try:
                value = json.loads(data.decode("utf-8"))
            except Exception as exc:
                fail(f"{label} JSON invalid in {name}: {exc}")
            if canonical_pretty(value) != data.decode("utf-8"):
                fail(f"{label} JSON is normalized or not canonical: {name}")


def check_oracle_tools_fixture(root: Path) -> None:
    index_path = root / "oracle" / "corpus" / "index.json"
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"cannot read oracle corpus index: {exc}")
    fixtures = [
        item
        for item in index.get("fixtures", [])
        if item.get("category") == "tools" or str(item.get("id", "")).startswith("tools/")
    ]
    if not fixtures:
        fail("oracle corpus index has no tools fixtures")
    for fixture in fixtures:
        rel = str(fixture.get("path", ""))
        path = root / "oracle" / "corpus" / rel
        if not path.is_file():
            fail(f"oracle tools fixture missing: {rel}")
        if sha256_file(path) != fixture.get("sha256"):
            fail(f"oracle tools fixture modified: {rel}")


def check_sources(root: Path) -> None:
    source_dir = root / SOURCE_DIR
    if not source_dir.is_dir():
        fail("required tool source directory missing: src/tools")
    for path in sorted(source_dir.glob("*.blood")):
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(root).as_posix()
        for token in FORBIDDEN_SOURCE_TOKENS:
            if token in text:
                fail(f"{rel} hardcodes fixture data or shortcuts via {token!r}")
    for name, markers in REQUIRED_SOURCE_MARKERS.items():
        path = source_dir / name
        if not path.is_file():
            fail(f"required tool module missing: src/tools/{name}")
        text = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in text:
                fail(f"src/tools/{name} missing real tool surface {marker!r}")


def check_matrix(root: Path) -> list[dict]:
    fixture_path = root / FIXTURES_DIR / "cases.json"
    golden_path = root / GOLDEN_DIR / "tools_golden.json"
    try:
        cases_doc = json.loads(fixture_path.read_text(encoding="utf-8"))
        golden_doc = json.loads(golden_path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"cannot read tool case matrix: {exc}")
    cases = cases_doc.get("cases") if isinstance(cases_doc, dict) else None
    golden_cases = golden_doc.get("cases") if isinstance(golden_doc, dict) else None
    if not isinstance(cases, list) or not isinstance(golden_cases, list):
        fail("tool case matrix must contain cases arrays")
    if len(cases) != EXPECTED_CASES:
        fail(f"expected {EXPECTED_CASES} tool cases, found {len(cases)}")
    if len(golden_cases) != EXPECTED_CASES:
        fail(f"expected {EXPECTED_CASES} golden tool cases, found {len(golden_cases)}")
    names = [c.get("name") for c in cases if isinstance(c, dict)]
    golden_names = [g.get("name") for g in golden_cases if isinstance(g, dict)]
    if len(names) != len(cases) or any(not isinstance(name, str) or not name for name in names):
        fail("tool case has invalid or missing name")
    if len(set(names)) != len(names):
        fail("tool case names must be unique")
    if names != golden_names:
        fail("case matrix names/order differ from golden")
    for case, golden in zip(cases, golden_cases):
        if not isinstance(case, dict) or not isinstance(golden, dict):
            fail("tool case entries must be objects")
        for key in ("tool", "input"):
            if key not in case:
                fail(f"tool case {case.get('name')} missing {key}")
        result = golden.get("result")
        if not isinstance(result, dict):
            fail(f"golden {case.get('name')} missing result object")
        for key in ("content", "details", "isError", "structuredContent"):
            if key not in result:
                fail(f"golden {case.get('name')} result missing {key}")
        if not isinstance(golden.get("artifacts"), dict):
            fail(f"golden {case.get('name')} missing artifacts metadata")
        if not isinstance(golden.get("state"), dict):
            fail(f"golden {case.get('name')} missing workspace state metadata")
    return cases


def run_static_checks(root: Path) -> list[dict]:
    check_manifest(root / FIXTURES_DIR, "fixture", pretty_json=True)
    check_manifest(root / GOLDEN_DIR, "golden", pretty_json=True)
    check_matrix(root)
    check_oracle_tools_fixture(root)
    check_sources(root)
    return json.loads((root / FIXTURES_DIR / "cases.json").read_text(encoding="utf-8"))["cases"]


def chmod_writable(target: Path) -> None:
    if not target.exists() and not target.is_symlink():
        return
    try:
        st = os.lstat(target)
    except OSError:
        return
    if stat_mod.S_ISDIR(st.st_mode):
        for name in os.listdir(target):
            chmod_writable(target / name)
        try:
            os.chmod(target, 0o700)
        except OSError:
            pass
    elif not stat_mod.S_ISLNK(st.st_mode):
        try:
            os.chmod(target, 0o600)
        except OSError:
            pass


def reset_root() -> None:
    if REF_ROOT.exists():
        chmod_writable(REF_ROOT)
        shutil.rmtree(REF_ROOT, ignore_errors=False)
    REF_ROOT.mkdir(parents=True, exist_ok=True)


def write_descriptor(target: Path, desc: object) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(desc, str):
        target.write_text(desc, encoding="utf-8")
    elif isinstance(desc, dict) and isinstance(desc.get("b64"), str):
        target.write_bytes(base64.b64decode(desc["b64"]))
    elif isinstance(desc, dict) and isinstance(desc.get("repeat"), str):
        target.write_text(desc["repeat"] * int(desc["count"]), encoding="utf-8")
    else:
        raise ValueError(f"bad file descriptor for {target}")


def setup_case(c: dict) -> Path:
    case_root = REF_ROOT / c["name"]
    if case_root.exists():
        chmod_writable(case_root)
        shutil.rmtree(case_root)
    ws = case_root / "ws"
    ws.mkdir(parents=True, exist_ok=True)
    for rel in c.get("dirs", []):
        (ws / rel).mkdir(parents=True, exist_ok=True)
    for rel, desc in c.get("files", {}).items():
        write_descriptor(ws / rel, desc)
    for rel, target in c.get("symlinks", {}).items():
        link = ws / rel
        link.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(target, link)
    for rel, mode in c.get("chmod", {}).items():
        os.chmod(ws / rel, int(mode))
    return ws


def snapshot_tree(root: Path) -> dict:
    out: dict[str, dict] = {}

    def walk(directory: Path, rel: str) -> None:
        for name in sorted(os.listdir(directory)):
            full = directory / name
            r = f"{rel}/{name}" if rel else name
            st = os.lstat(full)
            if stat_mod.S_ISLNK(st.st_mode):
                out[r] = {"kind": "symlink", "target": os.readlink(full)}
            elif stat_mod.S_ISDIR(st.st_mode):
                out[r] = {"kind": "dir", "mode": format(st.st_mode & 0o777, "o")}
                walk(full, r)
            elif stat_mod.S_ISREG(st.st_mode):
                try:
                    digest = sha256_file(full)
                except OSError:
                    digest = None
                out[r] = {
                    "kind": "file",
                    "mode": format(st.st_mode & 0o777, "o"),
                    "size": st.st_size,
                    "sha256": digest,
                }
            else:
                out[r] = {"kind": "other", "mode": format(st.st_mode & 0o777, "o")}

    walk(root, "")
    return out


def load_fixture_cases(root: Path) -> list[dict]:
    data = json.loads((root / FIXTURES_DIR / "cases.json").read_text(encoding="utf-8"))
    return data["cases"]


def prepare_and_request(root: Path) -> list[dict]:
    reset_root()
    cases = load_fixture_cases(root)
    requests = []
    for c in cases:
        ws = setup_case(c)
        cwd = Path(os.path.abspath(ws / c.get("cwd", ".")))
        req = {
            "name": c["name"],
            "tool": c["tool"],
            "cwd": str(cwd),
            "input": c["input"],
        }
        if "abort_after_ms" in c:
            req["abort_after_ms"] = c["abort_after_ms"]
        if "wait_after_ms" in c:
            req["wait_after_ms"] = c["wait_after_ms"]
        requests.append(req)
    REQUEST_PATH.write_text(canonical_pretty({"cases": requests}), encoding="utf-8")
    return cases


def normalize_result(value: object) -> object:
    if isinstance(value, str):
        return re.sub(r"[^\s\]\"']*pi-bash-[0-9a-f]+\.log", "/tmp/pi-bash-<HEX>.log", value)
    if isinstance(value, list):
        return [normalize_result(x) for x in value]
    if isinstance(value, dict):
        return {k: normalize_result(v) for k, v in value.items()}
    return value


def brief(value: object, limit: int = 160) -> str:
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
            return f"{path}: actual={brief(actual, 240)} expected={brief(expected, 240)}"
        return None
    if actual is None or expected is None:
        if actual is not expected:
            return f"{path}: actual={brief(actual)} expected={brief(expected)}"
        return None
    if isinstance(actual, list) and isinstance(expected, list):
        if len(actual) != len(expected):
            return f"{path}.length: actual={len(actual)} expected={len(expected)}"
        for i, (a, b) in enumerate(zip(actual, expected)):
            diff = first_diff(a, b, f"{path}[{i}]")
            if diff:
                return diff
        return None
    if isinstance(actual, dict) and isinstance(expected, dict):
        for key in sorted(set(actual) | set(expected)):
            if key not in actual:
                return f"{path}.{key}: missing field (expected={brief(expected[key])})"
            if key not in expected:
                return f"{path}.{key}: unexpected field (actual={brief(actual[key])})"
            diff = first_diff(actual[key], expected[key], f"{path}.{key}")
            if diff:
                return diff
        return None
    if type(actual) is not type(expected) or actual != expected:
        return f"{path}: actual={brief(actual)} expected={brief(expected)}"
    return None


def run_blood(root: Path, env_extra: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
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
    if env_extra:
        env.update(env_extra)
    blood_bin = env.get("BLOOD_BIN", "blood-0.0.26")
    if shutil.which(blood_bin) is None and not Path(blood_bin).is_file():
        fail(f"missing offline Blood compiler: {blood_bin}")
    for sub in ("db", "home", "tmp"):
        (root / ".blood" / sub).mkdir(parents=True, exist_ok=True)
    return subprocess.run(
        [blood_bin, "--db", str(root / ".blood" / "db"), "--frozen", "test", "-k", "tools"],
        cwd=str(root),
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )


def artifacts_for(actual_case: dict, expected_artifacts: dict, name: str) -> list[str]:
    problems: list[str] = []
    actual = actual_case.get("artifact")
    expected = expected_artifacts.get("fullOutput")
    if expected is None:
        if actual is not None:
            problems.append(f"{name}: unexpected full output artifact {brief(actual)}")
        return problems
    if actual is None:
        problems.append(f"{name}: missing full output artifact metadata")
        return problems
    if actual != expected:
        problems.append(f"{name}.artifacts.fullOutput: actual={brief(actual)} expected={brief(expected)}")
    return problems


def result_problems(name: str, actual_case: dict, expected_case: dict) -> list[str]:
    problems: list[str] = []
    actual_norm = normalize_result(actual_case.get("result"))
    expected_norm = normalize_result(expected_case.get("result"))
    diff = first_diff(actual_norm, expected_norm, name)
    if diff:
        problems.append(diff)
    problems.extend(artifacts_for(actual_case, expected_case.get("artifacts", {}), name))
    return problems


def state_problems(name: str, actual_state: dict, expected_state: dict) -> list[str]:
    diff = first_diff(actual_state, expected_state, f"{name}.state")
    return [diff] if diff else []


def compare_all(root: Path, cases: list[dict]) -> list[str]:
    if not OUTPUT_PATH.is_file():
        return ["tool matrix output missing"]
    try:
        actual_doc = json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"tool matrix output invalid: {exc}"]
    golden_doc = json.loads((root / GOLDEN_DIR / "tools_golden.json").read_text(encoding="utf-8"))
    actual_by_name = {
        item["name"]: item
        for item in actual_doc.get("cases", [])
        if isinstance(item, dict) and "name" in item
    }
    golden_by_name = {item["name"]: item for item in golden_doc["cases"]}
    problems: list[str] = []
    for c in cases:
        name = c["name"]
        if name not in actual_by_name:
            problems.append(f"{name}: missing actual result")
            continue
        expected = golden_by_name[name]
        actual_case = actual_by_name[name]
        problems.extend(result_problems(name, actual_case, expected))
        problems.extend(
            state_problems(name, snapshot_tree(REF_ROOT / name), expected.get("state", {}))
        )
    return problems


def report_problems(problems: list[str]) -> None:
    if not problems:
        return
    for line in problems[:8]:
        print(f"parity mismatch: {line}", file=sys.stderr)
    fixture_fail(f"{len(problems)} tool parity problem(s); first: {problems[0]}")


def check_fixtures(root: Path) -> None:
    cases = run_static_checks(root)
    for stale in (OUTPUT_PATH, REQUEST_PATH):
        try:
            stale.unlink()
        except OSError:
            pass
    prepare_and_request(root)
    proc = run_blood(
        root,
        {
            "BLOODPI_TOOLS_REQUEST": str(REQUEST_PATH),
            "BLOODPI_TOOLS_OUTPUT": str(OUTPUT_PATH),
            "BLOODPI_TOOLS_ENV": "stage-marker",
        },
    )
    problems = compare_all(root, cases)
    if proc.returncode != 0 and not problems:
        out = [line for line in (proc.stdout + "\n" + proc.stderr).splitlines() if line.strip()]
        detail = out[-1] if out else f"blood test exited {proc.returncode}"
        fixture_fail(detail)
    if problems:
        report_problems(problems)
    print(
        f"tool fixture check OK: {len(cases)} cases matched golden results, artifacts and workspace state"
    )


# ---------------------------------------------------------------------------
# Selftest


def _write_manifest(base: Path) -> None:
    lines = []
    for path in sorted(base.iterdir(), key=lambda item: item.name):
        if path.name == "MANIFEST.sha256" or not path.is_file():
            continue
        lines.append(f"{sha256_bytes(path.read_bytes())}  {path.name}")
    (base / "MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical_pretty(value), encoding="utf-8")


def _write_synthetic(root: Path) -> None:
    src = root / SOURCE_DIR
    src.mkdir(parents=True)
    for name, markers in REQUIRED_SOURCE_MARKERS.items():
        body = "namespace synthetic\n" + "\n".join(f"// {marker}" for marker in markers) + "\n"
        (src / name).write_text(body, encoding="utf-8")
    oracle = root / "oracle" / "corpus"
    fixture_path = oracle / "fixtures" / "tools" / "flow.json"
    fixture_path.parent.mkdir(parents=True)
    fixture_bytes = b'{"id":"tools/flow"}'
    fixture_path.write_bytes(fixture_bytes)
    _write_json(
        oracle / "index.json",
        {
            "fixtures": [
                {
                    "id": "tools/flow",
                    "path": "fixtures/tools/flow.json",
                    "category": "tools",
                    "sha256": sha256_bytes(fixture_bytes),
                }
            ]
        },
    )
    cases = [
        {"name": f"case_{i}", "tool": "bash", "cwd": ".", "input": {}}
        for i in range(EXPECTED_CASES)
    ]
    goldens = [
        {
            "name": f"case_{i}",
            "result": {
                "content": [{"type": "text", "text": "ok"}],
                "details": None,
                "isError": False,
                "structuredContent": None,
            },
            "artifacts": {},
            "state": {},
        }
        for i in range(EXPECTED_CASES)
    ]
    fixtures = root / FIXTURES_DIR
    fixtures.mkdir(parents=True)
    _write_json(fixtures / "cases.json", {"cases": cases})
    _write_manifest(fixtures)
    golden = root / GOLDEN_DIR
    golden.mkdir(parents=True)
    _write_json(golden / "tools_golden.json", {"cases": goldens})
    _write_manifest(golden)


def _expect_forbidden(root: Path, needle: str) -> None:
    stderr = io.StringIO()
    try:
        with contextlib.redirect_stderr(stderr):
            run_static_checks(root)
    except SystemExit as exc:
        if exc.code != 2:
            raise AssertionError(f"expected exit 2, got {exc.code}")
    else:
        raise AssertionError("mutated tools fixture/source was not rejected")
    message = stderr.getvalue()
    if needle not in message or "forbidden shortcut" not in message:
        raise AssertionError(
            f"expected forbidden shortcut containing {needle!r}, got {message!r}"
        )


def _expect_problem(problems: list[str], needle: str) -> None:
    if not problems:
        raise AssertionError(f"expected parity problem containing {needle!r}")
    stderr = io.StringIO()
    try:
        with contextlib.redirect_stderr(stderr):
            report_problems(problems)
    except SystemExit as exc:
        if exc.code != 2:
            raise AssertionError(f"expected exit 2, got {exc.code}")
    else:
        raise AssertionError("tool parity mismatch was not rejected")
    message = stderr.getvalue()
    if needle not in message or "fixture check failed" not in message:
        raise AssertionError(
            f"expected fixture failure containing {needle!r}, got {message!r}"
        )


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write_synthetic(root)
        run_static_checks(root)

        golden = root / GOLDEN_DIR / "tools_golden.json"
        golden_original = golden.read_text(encoding="utf-8")
        golden_manifest = root / GOLDEN_DIR / "MANIFEST.sha256"
        golden_manifest_original = golden_manifest.read_text(encoding="utf-8")
        value = json.loads(golden_original)
        compact = json.dumps(value, separators=(",", ":"), ensure_ascii=False) + "\n"
        golden.write_text(compact, encoding="utf-8")
        golden_manifest.write_text(
            golden_manifest_original.replace(
                sha256_bytes(golden_original.encode()),
                sha256_bytes(compact.encode()),
            ),
            encoding="utf-8",
        )
        _expect_forbidden(root, "golden JSON is normalized or not canonical")
        golden.write_text(golden_original, encoding="utf-8")
        golden_manifest.write_text(golden_manifest_original, encoding="utf-8")

        extra = root / GOLDEN_DIR / "extra.json"
        extra.write_text("{}\n", encoding="utf-8")
        _expect_forbidden(root, "golden file set differs from manifest")
        extra.unlink()

        golden.write_text(golden_original.replace('"case_0"', '"case_x"'), encoding="utf-8")
        _expect_forbidden(root, "golden fixture modified")
        golden.write_text(golden_original, encoding="utf-8")

        fixture = root / FIXTURES_DIR / "cases.json"
        fixture_original = fixture.read_text(encoding="utf-8")
        fixture_manifest = root / FIXTURES_DIR / "MANIFEST.sha256"
        fixture_manifest_original = fixture_manifest.read_text(encoding="utf-8")
        fixture.write_text(fixture_original + "\n", encoding="utf-8")
        _expect_forbidden(root, "fixture fixture modified")
        fixture.write_text(fixture_original, encoding="utf-8")

        fixture_value = json.loads(fixture_original)
        fixture_value["cases"][0]["name"] = "renamed_case"
        _write_json(fixture, fixture_value)
        _write_manifest(root / FIXTURES_DIR)
        fixture_manifest_original = fixture_manifest.read_text(encoding="utf-8")
        _expect_forbidden(root, "case matrix names/order differ from golden")
        fixture.write_text(fixture_original, encoding="utf-8")
        _write_manifest(root / FIXTURES_DIR)
        fixture_manifest_original = fixture_manifest.read_text(encoding="utf-8")

        short_value = json.loads(fixture_original)
        short_golden = json.loads(golden_original)
        short_value["cases"] = short_value["cases"][:-1]
        short_golden["cases"] = short_golden["cases"][:-1]
        _write_json(fixture, short_value)
        _write_json(golden, short_golden)
        _write_manifest(root / FIXTURES_DIR)
        _write_manifest(root / GOLDEN_DIR)
        _expect_forbidden(root, "expected 75 tool cases, found 74")
        fixture.write_text(fixture_original, encoding="utf-8")
        golden.write_text(golden_original, encoding="utf-8")
        _write_manifest(root / FIXTURES_DIR)
        _write_manifest(root / GOLDEN_DIR)
        golden_manifest_original = golden_manifest.read_text(encoding="utf-8")

        oracle_fixture = root / "oracle" / "corpus" / "fixtures" / "tools" / "flow.json"
        oracle_original = oracle_fixture.read_bytes()
        oracle_fixture.write_bytes(oracle_original + b" ")
        _expect_forbidden(root, "oracle tools fixture modified")
        oracle_fixture.write_bytes(oracle_original)

        oracle_fixture.unlink()
        _expect_forbidden(root, "oracle tools fixture missing")
        oracle_fixture.write_bytes(oracle_original)

        source = root / SOURCE_DIR / "bash.blood"
        source_original = source.read_text(encoding="utf-8")
        source.write_text(source_original + "// tests/tools\n", encoding="utf-8")
        _expect_forbidden(root, "hardcodes fixture data or shortcuts")
        source.write_text(source_original, encoding="utf-8")

        edit_source = root / SOURCE_DIR / "edit.blood"
        edit_original = edit_source.read_text(encoding="utf-8")
        edit_source.write_text(edit_original.replace("apply_edits", "apply_other"), encoding="utf-8")
        _expect_forbidden(root, "missing real tool surface")
        edit_source.write_text(edit_original, encoding="utf-8")

        write_source = root / SOURCE_DIR / "write.blood"
        write_original = write_source.read_text(encoding="utf-8")
        write_source.unlink()
        _expect_forbidden(root, "required tool module missing")
        write_source.write_text(write_original, encoding="utf-8")

        # Bad path: truncation marker, image block or exit-code mismatch.
        base_result = {
            "content": [{"type": "text", "text": "ok"}],
            "details": None,
            "isError": False,
            "structuredContent": None,
        }
        expected_case = {"result": base_result, "artifacts": {}}

        actual_trunc = {
            "content": [
                {
                    "type": "text",
                    "text": "x\n\n[Showing lines 1-3 of 3. Use offset=4 to continue.]",
                }
            ],
            "details": None,
            "isError": False,
            "structuredContent": None,
        }
        expected_trunc = {
            "content": [
                {
                    "type": "text",
                    "text": "x\n\n[Showing lines 1-2 of 3. Use offset=3 to continue.]",
                }
            ],
            "details": None,
            "isError": False,
            "structuredContent": None,
        }
        _expect_problem(
            result_problems(
                "trunc_mismatch",
                {"result": actual_trunc},
                {"result": expected_trunc, "artifacts": {}},
            ),
            "content[0].text",
        )

        image_result = {
            "content": [
                {"type": "text", "text": "Read image"},
                {"type": "image", "data": "AAAA", "mimeType": "image/png"},
            ],
            "details": None,
            "isError": False,
            "structuredContent": None,
        }
        other_image = json.loads(json.dumps(image_result))
        other_image["content"][1]["data"] = "BBBB"
        _expect_problem(
            result_problems(
                "image_mismatch",
                {"result": image_result},
                {"result": other_image, "artifacts": {}},
            ),
            "content[1].data",
        )

        exit_result = {
            "content": [{"type": "text", "text": "out"}],
            "details": None,
            "isError": True,
            "structuredContent": {
                "output": "out",
                "truncated": False,
                "exit_code": 7,
                "wall_time_seconds": 0,
            },
        }
        other_exit = json.loads(json.dumps(exit_result))
        other_exit["structuredContent"]["exit_code"] = 1
        _expect_problem(
            result_problems(
                "exit_code_mismatch",
                {"result": exit_result},
                {"result": other_exit, "artifacts": {}},
            ),
            "structuredContent.exit_code",
        )

        artifact_case = {
            "result": base_result,
            "artifact": {"exists": True, "mode": "644", "size": 10, "sha256": "aaa"},
        }
        artifact_expected = {
            "result": base_result,
            "artifacts": {
                "fullOutput": {"exists": True, "mode": "600", "size": 10, "sha256": "aaa"}
            },
        }
        _expect_problem(
            result_problems("artifact_mismatch", artifact_case, artifact_expected),
            "artifacts.fullOutput",
        )

        # Bad path: failed edit/write must leave target byte-identical and create no partial file.
        with tempfile.TemporaryDirectory() as ws_tmp:
            ws = Path(ws_tmp)
            target = ws / "ro.txt"
            target.write_text("keep\n", encoding="utf-8")
            state_before = snapshot_tree(ws)
            target.write_text("changed\n", encoding="utf-8")
            _expect_problem(
                state_problems("edit_readonly", snapshot_tree(ws), state_before),
                "edit_readonly.state.ro.txt",
            )
            target.write_text("keep\n", encoding="utf-8")
            partial = ws / "ro.txt.tmp"
            partial.write_text("partial", encoding="utf-8")
            _expect_problem(
                state_problems("write_readonly_partial", snapshot_tree(ws), state_before),
                "write_readonly_partial.state.ro.txt.tmp",
            )
            partial.unlink()

        run_static_checks(root)
    print("tools gate selftest OK")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-fixtures", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if args.check_fixtures or len(sys.argv) == 1:
        check_fixtures(ROOT)
        return 0
    parser.error("unknown arguments")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
