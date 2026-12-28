#!/usr/bin/env python3
"""Bad-path and happy-path tests for the golden oracle corpus."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CORPUS = ROOT / "oracle" / "corpus"
TOOL = CORPUS / "corpus_tool.py"
MANIFEST = ROOT / "oracle" / "manifest.json"


def run_tool(args, timeout=180):
    return subprocess.run(
        [sys.executable, str(TOOL), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=timeout,
    )


class CorpusTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="bloodpi-corpus-test-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def copy_corpus(self, name="corpus") -> Path:
        dst = self.tmp / name
        shutil.copytree(
            CORPUS,
            dst,
            ignore=shutil.ignore_patterns("tests", "__pycache__", "*.pyc"),
        )
        return dst

    def verify_temp(self, corpus_dir: Path, replay: bool = False):
        args = [
            "verify",
            "--corpus-dir",
            str(corpus_dir),
            "--manifest",
            str(MANIFEST),
        ]
        if not replay:
            args.append("--no-replay")
        return run_tool(args, timeout=240)

    def mutate_fixture(self, corpus_dir: Path, fixture_id: str, mutator):
        category, name = fixture_id.split("/", 1)
        path = corpus_dir / "fixtures" / category / f"{name}.json"
        fixture = json.loads(path.read_text(encoding="utf-8"))
        mutator(fixture)
        path.write_text(json.dumps(fixture, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return path

    def test_happy_offline_structural_verification(self):
        proc = run_tool(["verify", "--no-replay"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("corpus verified (offline structural): 16 fixtures, 12 categories", proc.stdout)
        self.assertIn("revision bloodpi-corpus-1", proc.stdout)

    def test_happy_fixtures_replay_deterministically_with_matching_hashes(self):
        proc = run_tool(["verify"], timeout=240)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("corpus verified (offline replay): 16 fixtures, 12 categories", proc.stdout)
        self.assertIn("index sha256", proc.stdout)

    def test_bad_fixture_depends_on_live_network(self):
        copied = self.copy_corpus()
        injected = {
            "schema": 1,
            "id": "providers/live-network",
            "category": "providers",
            "title": "Live provider fixture",
            "description": "Bad fixture that calls an external host.",
            "input": {
                "argv": [
                    "{PI}",
                    "--provider",
                    "mock",
                    "--base-url",
                    "https://api.openai.com/v1/chat/completions",
                ],
                "mock": {"mode": "text"},
            },
            "expected": {"exit_code": 0, "stdout": "hand-written\n", "stderr": ""},
        }
        target = copied / "fixtures" / "providers" / "live-network.json"
        target.write_text(json.dumps(injected, indent=2) + "\n", encoding="utf-8")
        proc = self.verify_temp(copied)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("network-dependent fixture", proc.stderr)
        self.assertIn("providers/live-network", proc.stderr)
        self.assertIn("offline", proc.stderr)

    def test_bad_hand_written_expectation_shortcut_headless_session_tools_providers(self):
        for fixture_id in (
            "headless/text",
            "session/basic",
            "tools/flow",
            "providers/openai-completions",
        ):
            with self.subTest(fixture_id=fixture_id):
                copied = self.copy_corpus("shortcut-group1-" + fixture_id.replace("/", "-"))

                def mutate(fixture):
                    fixture["expected"]["stdout"] = "hand-written expectation\n"
                    fixture["oracle"] = {"source": "hand-written", "runs": 1}

                self.mutate_fixture(copied, fixture_id, mutate)
                proc = self.verify_temp(copied)
                self.assertEqual(proc.returncode, 2)
                self.assertIn("forbidden shortcut", proc.stderr)
                self.assertIn(fixture_id, proc.stderr)

    def test_bad_tui_golden_contains_unstable_volatile_field(self):
        variants = [
            ("temp_path", 'pre /tmp/volatile-host-path/cwd post'),
            ("timestamp", 'pre 2026-12-28T15:00:00.000Z post'),
            ("cursor_blink", 'pre \x1b[?25h post'),
            ("uuid", 'pre 01a2bd57-29a7-755f-b0fa-eeeea2030b92 post'),
        ]
        for label, injected in variants:
            with self.subTest(label=label):
                copied = self.copy_corpus("tui-volatile-" + label)

                def mutate(fixture):
                    fixture["expected"]["frame"] = fixture["expected"]["frame"] + injected

                self.mutate_fixture(copied, "tui/startup", mutate)
                proc = self.verify_temp(copied)
                self.assertEqual(proc.returncode, 2)
                self.assertIn("unstable field in TUI golden", proc.stderr)
                self.assertIn("tui/startup", proc.stderr)

    def test_bad_hand_written_expectation_shortcut_tui_extensions_negative(self):
        for fixture_id in ("tui/startup", "extensions/tool", "negative/unknown-flag"):
            with self.subTest(fixture_id=fixture_id):
                copied = self.copy_corpus("shortcut-group2-" + fixture_id.replace("/", "-"))

                def mutate(fixture):
                    if "frame" in fixture["expected"]:
                        fixture["expected"]["frame"] += " hand-written-frame"
                    else:
                        fixture["expected"]["stdout"] = "hand-written expectation\n"
                    fixture["oracle"] = {"source": "hand-written", "runs": 1}

                self.mutate_fixture(copied, fixture_id, mutate)
                proc = self.verify_temp(copied)
                self.assertEqual(proc.returncode, 2)
                self.assertIn("forbidden shortcut", proc.stderr)
                self.assertIn(fixture_id, proc.stderr)

    def test_bad_expected_altered_without_reference_run(self):
        copied = self.copy_corpus()
        self.mutate_fixture(
            copied,
            "headless/text",
            lambda fixture: fixture["expected"].__setitem__("stdout", "forged\n"),
        )
        proc = self.verify_temp(copied)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("forbidden shortcut", proc.stderr)
        self.assertIn("headless/text", proc.stderr)
        self.assertIn("expected_sha256", proc.stderr)

    def test_bad_corpus_index_hash_drift(self):
        copied = self.copy_corpus()
        path = copied / "fixtures" / "cli" / "version.json"
        path.write_text(path.read_text(encoding="utf-8") + " ", encoding="utf-8")
        proc = self.verify_temp(copied)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("corpus fixture hash drift for cli/version", proc.stderr)


if __name__ == "__main__":
    unittest.main()
