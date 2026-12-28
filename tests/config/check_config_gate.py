#!/usr/bin/env python3
"""Gate for task 10 config/resources fixture and golden integrity.

Exits 0 when oracle fixtures, config fixtures and reference goldens match their
manifests and Blood sources do not hardcode fixture model/resource data. Exits 2
with a "forbidden shortcut" diagnostic on drift, tampering, or shortcuts.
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

SOURCE_FILES = [
    "src/core/config.blood",
    "src/core/models.blood",
    "src/core/credentials.blood",
    "src/core/resources.blood",
]

# Fixture identifiers and model/resource names that must come from the shared
# pi layout and models.json/auth.json files, never from compiled-in tables.
FORBIDDEN_TOKENS = [
    "tests/config/fixtures",
    "tests/config/golden",
    "Mock Chat Override",
    "mock-chat-2",
    "fixture-env-mock",
    "fixture-header-value",
    "fixture-auth-stored",
    "project-skill",
]


def fail(message: str) -> "NoReturn":
    print(f"forbidden shortcut: {message}", file=sys.stderr)
    raise SystemExit(2)


def canonical_pretty(value: object) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def check_oracle_fixtures(root: Path) -> None:
    index_path = root / "oracle" / "corpus" / "index.json"
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"cannot read oracle corpus index: {exc}")
    fixtures = index.get("fixtures") or []
    if not fixtures:
        fail("oracle corpus index has no fixtures")
    for fixture in fixtures:
        rel = str(fixture.get("path", ""))
        path = root / "oracle" / "corpus" / rel
        if not path.is_file():
            fail(f"oracle fixture missing: {rel}")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != fixture.get("sha256"):
            fail(f"oracle fixture modified: {rel}")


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


def check_manifest_tree(base: Path, manifest_path: Path, label: str, *, pretty_json: bool) -> None:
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


def check_sources(root: Path) -> None:
    sources = root / "src" / "core"
    for rel in SOURCE_FILES:
        path = root / rel
        if not path.is_file():
            fail(f"required config module missing: {rel}")
        text = path.read_text(encoding="utf-8")
        for token in FORBIDDEN_TOKENS:
            if token in text:
                fail(f"{rel} hardcodes fixture/oracle data {token!r} instead of loading the shared pi layout")
    config_text = (sources / "config.blood").read_text(encoding="utf-8")
    if 'CONFIG_DIR_NAME: str = ".pi"' not in config_text:
        fail("config.blood does not resolve the shared .pi config directory")


def run_checks(root: Path) -> None:
    check_oracle_fixtures(root)
    check_manifest_tree(
        root / "tests" / "config" / "golden",
        root / "tests" / "config" / "golden" / "MANIFEST.sha256",
        "golden",
        pretty_json=True,
    )
    check_manifest_tree(
        root / "tests" / "config" / "fixtures",
        root / "tests" / "config" / "fixtures" / "MANIFEST.sha256",
        "config",
        pretty_json=False,
    )
    check_sources(root)


def _write_synthetic(root: Path) -> None:
    src = root / "src" / "core"
    src.mkdir(parents=True)
    (src / "config.blood").write_text('namespace bloodpi.core.config\nconst CONFIG_DIR_NAME: str = ".pi"\n')
    for name in ("models", "credentials", "resources"):
        (src / f"{name}.blood").write_text(f"namespace bloodpi.core.{name}\n")

    oracle = root / "oracle" / "corpus"
    fixture_dir = oracle / "fixtures" / "session"
    fixture_dir.mkdir(parents=True)
    fixture_bytes = b'{"id":"basic"}'
    (fixture_dir / "basic.json").write_bytes(fixture_bytes)
    index = {
        "fixtures": [
            {
                "path": "fixtures/session/basic.json",
                "category": "session",
                "sha256": hashlib.sha256(fixture_bytes).hexdigest(),
            }
        ]
    }
    (oracle / "index.json").write_text(json.dumps(index))

    golden = root / "tests" / "config" / "golden"
    golden.mkdir(parents=True)
    golden_text = canonical_pretty({"ok": True})
    (golden / "sample.json").write_text(golden_text)
    (golden / "MANIFEST.sha256").write_text(f"{hashlib.sha256(golden_text.encode()).hexdigest()}  sample.json\n")

    fixtures = root / "tests" / "config" / "fixtures"
    fixtures.mkdir(parents=True)
    fixture_text = '{"theme":"light"}\n'
    (fixtures / "settings.json").write_text(fixture_text)
    (fixtures / "MANIFEST.sha256").write_text(f"{hashlib.sha256(fixture_text.encode()).hexdigest()}  settings.json\n")


def _expect_forbidden(root: Path, needle: str) -> None:
    stderr = io.StringIO()
    try:
        with contextlib.redirect_stderr(stderr):
            run_checks(root)
    except SystemExit as exc:
        if exc.code != 2:
            raise AssertionError(f"expected exit 2, got {exc.code}")
    else:
        raise AssertionError("mutated config fixture was not rejected")
    message = stderr.getvalue()
    if needle not in message or "forbidden shortcut" not in message:
        raise AssertionError(f"expected forbidden shortcut containing {needle!r}, got {message!r}")


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write_synthetic(root)
        run_checks(root)

        golden = root / "tests" / "config" / "golden" / "sample.json"
        manifest = golden.parent / "MANIFEST.sha256"
        original = golden.read_text()
        original_manifest = manifest.read_text()
        normalized = json.dumps({"ok": True}) + "\n"
        golden.write_text(normalized)
        manifest.write_text(
            original_manifest.replace(
                hashlib.sha256(original.encode()).hexdigest(),
                hashlib.sha256(normalized.encode()).hexdigest(),
            )
        )
        _expect_forbidden(root, "golden JSON is normalized or not canonical")
        golden.write_text(original)
        manifest.write_text(original_manifest)

        fixture = root / "tests" / "config" / "fixtures" / "settings.json"
        fixture.write_text('{"theme":"dark"}\n')
        _expect_forbidden(root, "config fixture modified")
        fixture.write_text('{"theme":"light"}\n')

        source = root / "src" / "core" / "models.blood"
        source_original = source.read_text()
        source.write_text(source_original + '\n// hardcoded mock-chat-2\n')
        _expect_forbidden(root, "hardcodes fixture/oracle data")
        source.write_text(source_original)

        oracle_fixture = root / "oracle" / "corpus" / "fixtures" / "session" / "basic.json"
        oracle_original = oracle_fixture.read_bytes()
        oracle_fixture.write_bytes(oracle_original + b" ")
        _expect_forbidden(root, "oracle fixture modified")
        oracle_fixture.write_bytes(oracle_original)

        run_checks(root)
    print("config gate selftest OK")
    return 0


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "--selftest":
        return selftest()
    if len(sys.argv) != 1:
        fail("usage: check_config_gate.py [--selftest]")
    run_checks(ROOT)
    print("config gate OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
