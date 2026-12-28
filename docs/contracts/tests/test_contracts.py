#!/usr/bin/env python3
"""Bad-path and happy-path tests for contract completeness and review."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CONTRACTS = ROOT / "docs" / "contracts"
CHECK = CONTRACTS / "check_contracts.py"
REVIEW = CONTRACTS / "review_contracts.py"


def run(script: Path, contracts_dir: Path | None = None):
    cmd = [sys.executable, str(script)]
    if contracts_dir is not None:
        cmd += ["--contracts-dir", str(contracts_dir)]
    return subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=60)


class ContractsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="bloodpi-contracts-test-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def copy_contracts(self) -> Path:
        dst = self.tmp / "contracts"
        shutil.copytree(CONTRACTS, dst)
        return dst

    def test_happy_contracts_complete(self):
        proc = run(CHECK)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("contracts OK:", proc.stdout)
        self.assertIn("lock verified", proc.stdout)

    def test_happy_contract_review(self):
        proc = run(REVIEW)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("contract review OK:", proc.stdout)

    def test_bad_missing_reference_surface(self):
        copied = self.copy_contracts()
        cli = copied / "cli.md"
        text = cli.read_text(encoding="utf-8")
        self.assertIn("--fork", text)
        cli.write_text(text.replace("--fork", "fork-flag-removed"), encoding="utf-8")
        proc = run(CHECK, copied)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("missing reference surface in cli.md", proc.stderr)
        self.assertIn("--fork", proc.stderr)
        self.assertNotIn("contracts OK:", proc.stdout)

    def test_bad_missing_section(self):
        copied = self.copy_contracts()
        rpc = copied / "rpc.md"
        rpc.write_text(rpc.read_text(encoding="utf-8").replace("## Framing and correlation", "## Framing"), encoding="utf-8")
        proc = run(CHECK, copied)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("missing required section in rpc.md: Framing and correlation", proc.stderr)

    def test_bad_shortcut_cli_rpc_session_tools_group(self):
        for filename in ("cli.md", "rpc.md", "session-format.md", "tools.md"):
            with self.subTest(filename=filename):
                copied = self.tmp / ("shortcut-group1-" + filename.replace(".", "-"))
                shutil.copytree(CONTRACTS, copied)
                path = copied / filename
                path.write_text(path.read_text(encoding="utf-8") + "\nCandidate-only footnote.\n", encoding="utf-8")
                proc = run(CHECK, copied)
                self.assertEqual(proc.returncode, 2)
                self.assertIn("forbidden shortcut", proc.stderr)
                self.assertIn(filename, proc.stderr)

    def test_bad_shortcut_provider_extension_tui_perf_security_group(self):
        for filename in ("providers.md", "extensions-bridge.md", "tui.md", "perf.md", "security.md"):
            with self.subTest(filename=filename):
                copied = self.tmp / ("shortcut-group2-" + filename.replace(".", "-"))
                shutil.copytree(CONTRACTS, copied)
                path = copied / filename
                path.write_text(path.read_text(encoding="utf-8") + "\nCandidate-only footnote.\n", encoding="utf-8")
                proc = run(CHECK, copied)
                self.assertEqual(proc.returncode, 2)
                self.assertIn("forbidden shortcut", proc.stderr)
                self.assertIn(filename, proc.stderr)

    def test_bad_unobserved_behavior_invented(self):
        copied = self.copy_contracts()
        path = copied / "providers.md"
        text = path.read_text(encoding="utf-8")
        marker = "## Evidence"
        self.assertIn(marker, text)
        claimed = "- Candidate supports teleport streaming without any reference observation.\n"
        path.write_text(text.replace(marker, claimed + "\n" + marker), encoding="utf-8")
        proc = run(REVIEW, copied)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("unsupported claim in providers.md", proc.stderr)
        self.assertIn("teleport streaming", proc.stderr)

    def test_bad_unknown_source_reference(self):
        copied = self.copy_contracts()
        path = copied / "tui.md"
        path.write_text(
            path.read_text(encoding="utf-8") + "\n- Invented behavior [src: MADE-UP-SOURCE].\n",
            encoding="utf-8",
        )
        proc = run(REVIEW, copied)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("unsupported source reference 'MADE-UP-SOURCE'", proc.stderr)

    def test_bad_source_hash_drift(self):
        copied = self.copy_contracts()
        sources_path = copied / "reference" / "sources.json"
        doc = json.loads(sources_path.read_text(encoding="utf-8"))
        for entry in doc["sources"]:
            if entry["id"] == "CLI_HELP":
                entry["sha256"] = "0" * 64
        sources_path.write_text(json.dumps(doc), encoding="utf-8")
        proc = run(CHECK, copied)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("source hash drift for CLI_HELP", proc.stderr)


if __name__ == "__main__":
    unittest.main()
