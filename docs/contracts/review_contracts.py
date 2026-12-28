#!/usr/bin/env python3
"""Provenance reviewer: reject unsupported contract claims."""

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = DEFAULT_DIR.parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contracts-dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()

    contracts_dir = args.contracts_dir.resolve()
    reference_dir = contracts_dir / "reference"
    try:
        sources = {
            entry["id"]: entry
            for entry in json.loads((reference_dir / "sources.json").read_text(encoding="utf-8"))["sources"]
        }
        surface = json.loads((reference_dir / "surface.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, KeyError) as exc:
        print(f"contract review error: invalid reference metadata: {exc}", file=sys.stderr)
        return 2

    errors: list[str] = []
    for filename in surface.get("contracts", {}):
        path = contracts_dir / filename
        if not path.is_file():
            errors.append(f"missing contract file: {filename}")
            continue
        text = path.read_text(encoding="utf-8")
        if not re.search(r"^## Evidence\s*$", text, re.M):
            errors.append(f"{filename}: missing Evidence section")
        if not re.search(r"^## Failure rules\s*$", text, re.M):
            errors.append(f"{filename}: missing Failure rules section")

        section = None
        in_code = False
        cited: set[str] = set()
        evidence_lines: list[str] = []
        for lineno, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            if line.startswith("## "):
                section = line[3:].strip()
                continue
            if line.startswith("# "):
                continue
            if not stripped:
                continue
            if section == "Evidence":
                evidence_lines.append(line)
                continue
            src_tags = re.findall(r"\[src:\s*([^\]]+)\]", line)
            assumptions = re.findall(r"\[assumption:\s*([^\]]+)\]", line)
            if not src_tags and not assumptions:
                errors.append(
                    f"unsupported claim in {filename}:{lineno}: {stripped[:140]} "
                    f"(not observed in reference sources and not marked [assumption: ...])"
                )
                continue
            for tag in src_tags:
                for sid in [part for part in re.split(r"[,\s]+", tag.strip()) if part]:
                    if sid not in sources:
                        errors.append(f"unsupported source reference {sid!r} in {filename}:{lineno}")
                    else:
                        cited.add(sid)
        evidence_text = "\n".join(evidence_lines)
        for sid in sorted(cited):
            if sid not in evidence_text:
                errors.append(f"source {sid!r} cited in {filename} but missing from its Evidence section")

    if errors:
        for error in errors:
            print(f"contract review error: {error}", file=sys.stderr)
        return 2
    print(
        f"contract review OK: {len(surface.get('contracts', {}))} contracts, "
        f"all claims reference-backed or marked assumptions"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
