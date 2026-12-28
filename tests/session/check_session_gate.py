#!/usr/bin/env python3
"""Gate for session fixture integrity and canonical persistence format.

Exits 0 when the oracle session fixtures are untouched and every golden session
fixture is stored canonically. Exits 2 with a "forbidden shortcut" diagnostic when
oracle fixtures were edited, golden fixtures drifted, or files were rewritten in a
normalized/pretty format.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def fail(message: str) -> "NoReturn":
    print(f"forbidden shortcut: {message}", file=sys.stderr)
    raise SystemExit(2)


def canonical_json(value: object) -> str:
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def check_oracle_fixtures(root: Path) -> None:
    index_path = root / "oracle" / "corpus" / "index.json"
    try:
        index = json.loads(index_path.read_text())
    except Exception as exc:  # pragma: no cover - defensive
        fail(f"cannot read oracle corpus index: {exc}")
    session_fixtures = [f for f in index.get("fixtures", []) if f.get("category") == "session" or str(f.get("id", "")).startswith("session/")]
    if not session_fixtures:
        fail("oracle corpus index has no session fixtures")
    for fixture in session_fixtures:
        path = root / "oracle" / "corpus" / fixture["path"]
        if not path.is_file():
            fail(f"oracle fixture missing: {fixture['path']}")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != fixture.get("sha256"):
            fail(f"oracle fixture modified: {fixture['path']}")


def check_golden_manifest(root: Path) -> None:
    golden = root / "tests" / "session" / "golden"
    manifest_path = golden / "MANIFEST.sha256"
    if not manifest_path.is_file():
        fail("golden manifest missing")
    entries: dict[str, str] = {}
    for line in manifest_path.read_text().splitlines():
        if not line:
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2:
            fail(f"golden manifest malformed: {line}")
        digest, name = parts
        entries[name] = digest
    actual_files = sorted(p.name for p in golden.iterdir() if p.name != "MANIFEST.sha256")
    if sorted(entries) != actual_files:
        fail(f"golden file set differs from manifest: {actual_files}")
    for name in actual_files:
        data = (golden / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != entries[name]:
            fail(f"golden fixture modified: {name}")


def check_canonical_format(root: Path) -> None:
    golden = root / "tests" / "session" / "golden"
    for path in sorted(golden.iterdir()):
        if path.name == "MANIFEST.sha256":
            continue
        # Intentionally malformed fixtures must keep their corrupt bytes verbatim;
        # their exact bytes are protected by MANIFEST.sha256 above.
        if path.name.startswith("malformed_") and path.suffix == ".jsonl":
            continue
        text = path.read_text()
        if path.suffix == ".jsonl":
            if not text.endswith("\n"):
                fail(f"golden JSONL lacks final newline: {path.name}")
            lines = text.splitlines()
            if any(not line for line in lines):
                fail(f"golden JSONL contains blank lines: {path.name}")
            for number, line in enumerate(lines, 1):
                try:
                    value = json.loads(line)
                except json.JSONDecodeError as exc:
                    fail(f"golden JSONL invalid line {number} in {path.name}: {exc}")
                if canonical_json(value) != line:
                    fail(f"golden JSONL is normalized or not canonical: {path.name}:{number}")
        elif path.suffix == ".json":
            try:
                value = json.loads(text)
            except json.JSONDecodeError as exc:
                fail(f"golden JSON invalid in {path.name}: {exc}")
            if canonical_json(value) != text:
                fail(f"golden JSON is normalized or not canonical: {path.name}")


def run_checks(root: Path) -> None:
    check_oracle_fixtures(root)
    check_golden_manifest(root)
    check_canonical_format(root)


def _write_synthetic(root: Path) -> None:
    fixture_path = root / "oracle" / "corpus" / "fixtures" / "session" / "basic.json"
    fixture_path.parent.mkdir(parents=True)
    fixture_bytes = b'{"type":"session","version":3,"id":"s1","timestamp":"2025-01-01T00:00:00.000Z","cwd":"/w"}'
    fixture_path.write_bytes(fixture_bytes)
    index = {"fixtures": [{"path": "fixtures/session/basic.json", "category": "session", "sha256": hashlib.sha256(fixture_bytes).hexdigest()}]}
    index_path = root / "oracle" / "corpus" / "index.json"
    index_path.write_text(json.dumps(index))
    golden = root / "tests" / "session" / "golden"
    golden.mkdir(parents=True)
    files = {
        "full.jsonl": '{"type":"session","version":3,"id":"s1"}\n',
        "tree.json": '{"roots":[]}',
    }
    manifest_lines: list[str] = []
    for name, text in files.items():
        (golden / name).write_text(text)
        manifest_lines.append(f"{hashlib.sha256(text.encode()).hexdigest()}  {name}")
    (golden / "MANIFEST.sha256").write_text("\n".join(manifest_lines) + "\n")


def _expect_forbidden(root: Path, needle: str) -> None:
    stderr = io.StringIO()
    try:
        with contextlib.redirect_stderr(stderr):
            run_checks(root)
    except SystemExit as exc:
        if exc.code != 2:
            raise AssertionError(f"expected exit 2, got {exc.code}")
    else:
        raise AssertionError("mutated fixture was not rejected")
    message = stderr.getvalue()
    if needle not in message or "forbidden shortcut" not in message:
        raise AssertionError(f"expected forbidden shortcut diagnostic containing {needle!r}, got {message!r}")


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write_synthetic(root)
        run_checks(root)
        golden = root / "tests" / "session" / "golden"
        full = golden / "full.jsonl"
        manifest = golden / "MANIFEST.sha256"
        original = full.read_text()
        original_manifest = manifest.read_text()
        normalized = '{\"type\": \"session\", \"version\": 3, \"id\": \"s1\"}\n'
        full.write_text(normalized)
        manifest.write_text(original_manifest.replace(hashlib.sha256(original.encode()).hexdigest(), hashlib.sha256(normalized.encode()).hexdigest()))
        _expect_forbidden(root, "golden JSONL is normalized or not canonical")
        full.write_text(original)
        manifest.write_text(original_manifest)
        full.write_text(original.replace('"s1"', '"s2"'))
        _expect_forbidden(root, "golden fixture modified")
        full.write_text(original)
        fixture_path = root / "oracle" / "corpus" / "fixtures" / "session" / "basic.json"
        fixture_original = fixture_path.read_bytes()
        fixture_path.write_bytes(fixture_original + b" ")
        _expect_forbidden(root, "oracle fixture modified")
        fixture_path.write_bytes(fixture_original)
        run_checks(root)
    print("session gate selftest OK")
    return 0


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "--selftest":
        return selftest()
    if len(sys.argv) != 1:
        fail("usage: check_session_gate.py [--selftest]")
    run_checks(ROOT)
    print("session gate OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
