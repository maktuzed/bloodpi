#!/usr/bin/env python3
"""Unittest wrapper for the parity judge planted-failure self-tests."""

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ParityJudgeTest(unittest.TestCase):
    def test_selftest_passes(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "tests" / "parity" / "selftest.py")],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("parity judge selftest OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
