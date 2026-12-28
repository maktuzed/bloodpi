#!/usr/bin/env python3
"""Bad-path and happy-path tests for the frozen oracle harness."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "record_oracle.sh"
REAL_MANIFEST = ROOT / "oracle" / "manifest.json"
REAL_PROBE = ROOT / "oracle" / "probes" / "basic.json"


def run(args, env=None, cwd=None):
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(
        [str(SCRIPT), *args],
        cwd=str(cwd or ROOT),
        env=merged_env,
        capture_output=True,
        text=True,
        timeout=180,
    )


def make_fake_oracle(base: Path, version="1.12.0", help_body="fake help", counter=False, env_echo=False):
    root = base / "fake"
    package_root = root / "pkgroot"
    package_dir = package_root / "node_modules" / "@earendil-works" / "pi-coding-agent"
    bundle = package_dir / "dist" / "bundle"
    bundle.mkdir(parents=True, exist_ok=True)
    (package_root / "package.json").write_text(
        json.dumps({"name": "@earendil-works/pi-coding-agent-install", "version": version}), encoding="utf-8"
    )
    (package_root / "package-lock.json").write_text('{"lockfileVersion": 3}\n', encoding="utf-8")
    (package_dir / "package.json").write_text(
        json.dumps({"name": "@earendil-works/pi-coding-agent", "version": version}), encoding="utf-8"
    )
    (bundle / "cli.js").write_text("// fake bundle\n", encoding="utf-8")

    pi_bin = root / "pi"
    node_bin = root / "node"
    counter_file = root / "counter"
    help_lines = []
    if counter:
        help_lines += [
            f"if read -r c < {counter_file}; then :; else c=0; fi",
            "c=$((c + 1))",
            f"echo \"$c\" > {counter_file}",
            'echo "counter=$c"',
        ]
    else:
        help_lines.append(f'echo "{help_body}"')
    if env_echo:
        help_lines.append('echo "key=${OPENAI_API_KEY:-unset}"')
        help_lines.append('echo "cwd=$PWD"')
    pi_bin.write_text(
        "#!/bin/sh\n"
        'if [ "${1:-}" = "--version" ]; then\n'
        f"  echo '{version}'\n"
        "  exit 0\n"
        "fi\n"
        'if [ "${1:-}" = "--help" ]; then\n'
        + "".join(f"  {line}\n" for line in help_lines)
        + "  exit 0\n"
        "fi\n"
        "exit 1\n",
        encoding="utf-8",
    )
    node_bin.write_text("#!/bin/sh\necho 'v22.23.2'\n", encoding="utf-8")
    pi_bin.chmod(0o755)
    node_bin.chmod(0o755)
    return root, pi_bin, node_bin, package_root


class OracleHarnessTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="bloodpi-oracle-test-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def freeze_fake(self, base, **kwargs):
        root, pi_bin, node_bin, package_root = make_fake_oracle(base, **kwargs)
        manifest = base / "manifest.json"
        proc = run([
            "freeze", "--manifest", str(manifest),
            "--pi-bin", str(pi_bin), "--node-bin", str(node_bin), "--package-root", str(package_root),
        ])
        return proc, manifest, root, pi_bin, node_bin, package_root

    def test_bad_missing_reference_binary(self):
        missing = self.tmp / "does-not-exist" / "pi"
        proc = run(["verify", "--manifest", str(REAL_MANIFEST), "--pi-bin", str(missing)])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("missing reference binary", proc.stderr)
        self.assertIn(str(missing), proc.stderr)
        self.assertNotIn("oracle verified", proc.stdout)

        manifest = self.tmp / "never.json"
        proc = run(["freeze", "--manifest", str(manifest), "--pi-bin", str(missing)])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("missing reference binary", proc.stderr)
        self.assertFalse(manifest.exists())

    def test_bad_wrong_version_rejected(self):
        proc, manifest, *_ = self.freeze_fake(self.tmp / "wrong-version", version="1.11.0")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("oracle version mismatch", proc.stderr)
        self.assertNotIn("oracle frozen", proc.stdout)
        self.assertFalse(manifest.exists())

    def test_bad_hash_shortcut_rejected(self):
        proc, manifest, root, pi_bin, *_ = self.freeze_fake(self.tmp / "shortcut")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        # Same printed version, different frozen bytes: manifest must reject it.
        pi_bin.write_text(pi_bin.read_text(encoding="utf-8") + "# changed without version bump\n", encoding="utf-8")
        proc = run(["verify", "--manifest", str(manifest)])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("oracle hash mismatch for pi_bin_sha256", proc.stderr)
        self.assertIn(str(pi_bin), proc.stderr)
        self.assertNotIn("oracle verified", proc.stdout)


    def test_bad_manifest_version_string_rejected(self):
        # A manifest claiming 1.12.0 cannot stand in for executing the frozen binary.
        proc, manifest, root, pi_bin, node_bin, package_root = self.freeze_fake(self.tmp / "lie-version", version="1.11.0")
        self.assertEqual(proc.returncode, 2)
        real_host = json.loads(REAL_MANIFEST.read_text(encoding="utf-8"))["oracle"]["host"]
        fake_manifest = self.tmp / "fake-manifest.json"
        fake_manifest.write_text(
            json.dumps({
                "schema": 1,
                "oracle": {
                    "version": "1.12.0",
                    "version_output": "1.12.0",
                    "node_version": "v22.23.2",
                    "pi_bin": str(pi_bin),
                    "node_bin": str(node_bin),
                    "package_root": str(package_root),
                    "package_dir": str(package_root / "node_modules" / "@earendil-works" / "pi-coding-agent"),
                    "bundle_cli": str(package_root / "node_modules" / "@earendil-works" / "pi-coding-agent" / "dist" / "bundle" / "cli.js"),
                    "host": real_host,
                    "hashes": {},
                },
            }),
            encoding="utf-8",
        )
        proc = run(["verify", "--manifest", str(fake_manifest)])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("oracle version mismatch", proc.stderr)
        self.assertIn(str(pi_bin), proc.stderr)

    def test_freeze_is_deterministic(self):
        root, pi_bin, node_bin, package_root = make_fake_oracle(self.tmp / "det")
        args_base = [
            "--pi-bin", str(pi_bin), "--node-bin", str(node_bin), "--package-root", str(package_root),
        ]
        one = self.tmp / "one.json"
        two = self.tmp / "two.json"
        for out in (one, two):
            proc = run(["freeze", "--manifest", str(out), *args_base])
            self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(one.read_text(encoding="utf-8"), two.read_text(encoding="utf-8"))

    def test_bad_probe_non_identical_runs(self):
        proc, manifest, root, *_ = self.freeze_fake(self.tmp / "drifting", counter=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        fixture = self.tmp / "probe.json"
        proc = run(["record-probe", "--manifest", str(manifest), "--out", str(fixture)])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        proc = run(["probe", "--manifest", str(manifest), "--fixture", str(fixture)])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("non-identical oracle probe runs", proc.stderr)

    def test_bad_probe_golden_mismatch(self):
        fixture = json.loads(REAL_PROBE.read_text(encoding="utf-8"))
        fixture["expected"] = fixture["expected"] + "\nunexpected drift\n"
        tampered = self.tmp / "tampered-probe.json"
        tampered.write_text(json.dumps(fixture), encoding="utf-8")
        proc = run(["probe", "--manifest", str(REAL_MANIFEST), "--fixture", str(tampered)])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("mismatch against recorded golden", proc.stderr)

    def test_probe_isolates_env_and_cwd(self):
        proc, manifest, root, *_ = self.freeze_fake(self.tmp / "env", env_echo=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        fixture = self.tmp / "probe.json"
        proc = run(
            ["record-probe", "--manifest", str(manifest), "--out", str(fixture)],
            env={"OPENAI_API_KEY": "oracle-canary-record"},
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        recorded = json.loads(fixture.read_text(encoding="utf-8"))
        self.assertIn("key=unset", recorded["expected"])
        self.assertNotIn("oracle-canary-record", recorded["expected"])
        for canary, cwd in (("oracle-canary-a", self.tmp), ("oracle-canary-b", ROOT)):
            proc = run(
                ["probe", "--manifest", str(manifest), "--fixture", str(fixture)],
                env={"OPENAI_API_KEY": canary},
                cwd=cwd,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertNotIn(canary, proc.stdout + proc.stderr)
            self.assertIn("2 identical isolated runs", proc.stdout)

    def test_happy_real_oracle_probe(self):
        proc = run(["verify", "--manifest", str(REAL_MANIFEST)])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("oracle verified: pi 1.12.0", proc.stdout)
        proc = run(
            ["probe", "--manifest", str(REAL_MANIFEST), "--fixture", str(REAL_PROBE)],
            env={"OPENAI_API_KEY": "oracle-canary-real", "ANTHROPIC_API_KEY": "oracle-canary-real"},
            cwd=self.tmp,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("probe ok: pi-cli-basic-v1", proc.stdout)
        self.assertIn("2 identical isolated runs", proc.stdout)


if __name__ == "__main__":
    unittest.main()
