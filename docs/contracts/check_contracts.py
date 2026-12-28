#!/usr/bin/env python3
"""Completeness and frozen-lock checker for the bloodpi contract set."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

DEFAULT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = DEFAULT_DIR.parent.parent


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def emit_errors(errors: list[str]) -> None:
    for error in errors:
        print(f"contract check error: {error}", file=sys.stderr)
    if errors:
        raise SystemExit(2)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contracts-dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--lock", type=Path, default=None)
    parser.add_argument("--no-lock", action="store_true", help="check completeness only")
    parser.add_argument("--write-lock", action="store_true", help="write frozen contract lock after checks pass")
    args = parser.parse_args()

    contracts_dir = args.contracts_dir.resolve()
    root = args.root.resolve()
    reference_dir = contracts_dir / "reference"
    sources_path = reference_dir / "sources.json"
    surface_path = reference_dir / "surface.json"
    lock_path = args.lock or (reference_dir / "contracts.lock.json")

    errors: list[str] = []
    if not sources_path.is_file():
        emit_errors([f"missing sources manifest: {sources_path}"])
    if not surface_path.is_file():
        emit_errors([f"missing surface snapshot: {surface_path}"])
    try:
        sources_doc = json.loads(sources_path.read_text(encoding="utf-8"))
        surface = json.loads(surface_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        emit_errors([f"invalid reference metadata: {exc}"])

    source_map = {entry["id"]: entry for entry in sources_doc.get("sources", [])}
    for sid, entry in sorted(source_map.items()):
        path = Path(entry["path"])
        if not path.is_absolute():
            path = root / path
        if not path.is_file():
            errors.append(f"source drift for {sid}: missing file {path}")
            continue
        if entry.get("sha256") and entry.get("verify_hash", True):
            actual = sha256_file(path)
            if actual != entry["sha256"]:
                errors.append(
                    f"source hash drift for {sid} at {path}: expected {entry['sha256']}, got {actual}"
                )

    contracts = surface.get("contracts", {})
    surface_count = 0
    for filename, cfg in contracts.items():
        path = contracts_dir / filename
        if not path.is_file():
            errors.append(f"missing contract file: {filename}")
            continue
        text = path.read_text(encoding="utf-8")
        for section in cfg.get("required_sections", []):
            if not re.search(rf"^## {re.escape(section)}\s*$", text, re.M):
                errors.append(f"missing required section in {filename}: {section} (invariant: every contract names required sections)")
        for category, tokens in cfg.get("surfaces", {}).items():
            for token in tokens:
                surface_count += 1
                if token not in text:
                    errors.append(
                        f"missing reference surface in {filename}: {token!r} ({category}) "
                        f"(invariant: every observed reference surface is documented before implementation)"
                    )

    if errors:
        emit_errors(errors)

    if args.write_lock:
        lock = {
            "schema": 1,
            "revision": "bloodpi-contracts-v1",
            "contracts": {name: sha256_file(contracts_dir / name) for name in sorted(contracts)},
            "surface_sha256": sha256_file(surface_path),
            "sources_sha256": sha256_file(sources_path),
        }
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = lock_path.with_name(lock_path.name + ".tmp")
        tmp.write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        tmp.replace(lock_path)
        print(f"contract lock written: {len(lock['contracts'])} contracts -> {lock_path}")
        return 0

    if not args.no_lock:
        if not lock_path.is_file():
            emit_errors([f"missing frozen contract lock: {lock_path}"])
        try:
            lock = json.loads(lock_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            emit_errors([f"invalid frozen contract lock {lock_path}: {exc}"])
        for key, actual_path in (("surface_sha256", surface_path), ("sources_sha256", sources_path)):
            expected = lock.get(key)
            got = sha256_file(actual_path)
            if expected != got:
                emit_errors([
                    f"forbidden shortcut: frozen reference metadata differs from contract lock: {actual_path.name} "
                    f"(expected {expected}, got {got}); create a dated revision backed by oracle evidence"
                ])
        for filename in sorted(contracts):
            path = contracts_dir / filename
            expected = lock.get("contracts", {}).get(filename)
            got = sha256_file(path)
            if expected != got:
                emit_errors([
                    f"forbidden shortcut: contract field edited or changed without an oracle-backed revision: "
                    f"{filename} (expected {expected}, got {got}); report the forbidden shortcut"
                ])

    print(
        f"contracts OK: {len(contracts)} files, {surface_count} surfaces, "
        f"{len(source_map)} sources, lock verified"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
