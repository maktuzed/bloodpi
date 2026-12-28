#!/usr/bin/env python3
"""Durability gate wrapper for the session store.

Runs the Blood session durability test (read-only/ENOSPC failure leaves the old
file valid and rolls back in-memory state). Exits 0 on success and exits 2 with
a diagnostic on any failure so callers observe the gate contract.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    env = os.environ.copy()
    env["BLOOD_DB"] = str(ROOT / ".blood" / "db")
    env["BLOOD_OBJ_CACHE"] = "off"
    env["BLOOD_OFFLINE"] = "1"
    env["BLOOD_TOOLCHAIN"] = "local"
    env["HOME"] = str(ROOT / ".blood" / "home")
    env["TMPDIR"] = str(ROOT / ".blood" / "tmp")
    for name in ("BLOOD_PKG_CACHE", "BLOOD_CACHE_DIR", "XDG_CACHE_HOME"):
        env.pop(name, None)
    command = [
        "blood-0.0.25",
        "--db",
        str(ROOT / ".blood" / "db"),
        "--frozen",
        "test",
        "-k",
        "read-only write failure",
    ]
    completed = subprocess.run(command, cwd=ROOT, env=env, text=True, capture_output=True)
    if completed.returncode != 0:
        print("session durability check FAIL: read-only/ENOSPC write did not preserve old state", file=sys.stderr)
        if completed.stdout:
            sys.stderr.write(completed.stdout)
        if completed.stderr:
            sys.stderr.write(completed.stderr)
        return 2
    if "passed=1" not in completed.stdout:
        print("session durability check FAIL: durability test did not execute", file=sys.stderr)
        sys.stderr.write(completed.stdout)
        return 2
    print("session durability check OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
