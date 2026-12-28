#!/usr/bin/env python3
"""Freeze, verify and probe the reference pi 1.12.0 oracle."""

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = ROOT / "oracle" / "manifest.json"
DEFAULT_PROBE = ROOT / "oracle" / "probes" / "basic.json"
EXPECTED_VERSION = "1.12.0"
GENERATOR_VERSION = "bloodpi-oracle-1"
DEFAULT_CORPUS_ID = "bloodpi-pi-1.12.0-v1"
DEFAULTS = {
    "pi_bin": Path("/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/bin/pi"),
    "node_bin": Path("/nix/store/gf597zf0ysgbngwb92baxgxjd02px6jh-nodejs-22.23.2/bin/node"),
    "package_root": Path("/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi"),
}
PACKAGE_REL = Path("node_modules/@earendil-works/pi-coding-agent")
BUNDLE_REL = Path("dist/bundle/cli.js")
BASIC_COMMANDS = [
    {"name": "version", "args": ["--version"]},
    {"name": "help", "args": ["--help"]},
]


def fail(message: str) -> None:
    print(f"oracle error: {message}", file=sys.stderr)
    raise SystemExit(2)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def require_file(path: Path, label: str) -> None:
    if not path.is_file():
        fail(f"missing {label}: {path}")
    if label in ("reference binary", "node runtime") and not os.access(path, os.X_OK):
        fail(f"{label} is not executable: {path}")


def clean_env(sandbox: Path) -> dict[str, str]:
    return {
        "PATH": "/usr/bin:/bin",
        "HOME": str(sandbox / "home"),
        "TMPDIR": str(sandbox / "tmp"),
        "XDG_CONFIG_HOME": str(sandbox / "xdg-config"),
        "XDG_CACHE_HOME": str(sandbox / "xdg-cache"),
        "XDG_DATA_HOME": str(sandbox / "xdg-data"),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "TERM": "dumb",
        "NO_COLOR": "1",
        "CI": "1",
    }


def make_sandbox() -> Path:
    sandbox = Path(tempfile.mkdtemp(prefix="bloodpi-oracle-"))
    for name in ("home", "tmp", "xdg-config", "xdg-cache", "xdg-data", "cwd"):
        (sandbox / name).mkdir(parents=True, exist_ok=True)
    return sandbox


def run_version(executable: Path, args: list[str], label: str, sandbox: Path | None = None) -> str:
    own = sandbox is None
    if sandbox is None:
        sandbox = make_sandbox()
    try:
        proc = subprocess.run(
            [str(executable), *args],
            cwd=str(sandbox / "cwd"),
            env=clean_env(sandbox),
            capture_output=True,
            timeout=60,
        )
    except OSError as exc:
        fail(f"cannot execute {label} {executable}: {exc}")
    finally:
        if own:
            shutil.rmtree(sandbox, ignore_errors=True)
    if proc.returncode != 0:
        stderr = proc.stderr.decode("utf-8", "replace").strip()
        fail(f"{label} command failed for {executable}: exit {proc.returncode}: {stderr[:200]}")
    return proc.stdout.decode("utf-8", "replace").strip()


def resolve_paths(args: argparse.Namespace, manifest: dict | None = None) -> dict[str, Path]:
    source = manifest["oracle"] if manifest else None
    pi_bin = Path(args.pi_bin) if getattr(args, "pi_bin", None) else Path(source["pi_bin"]) if source else DEFAULTS["pi_bin"]
    node_bin = Path(args.node_bin) if getattr(args, "node_bin", None) else Path(source["node_bin"]) if source else DEFAULTS["node_bin"]
    package_root = (
        Path(args.package_root)
        if getattr(args, "package_root", None)
        else Path(source["package_root"])
        if source
        else DEFAULTS["package_root"]
    )
    return {
        "pi_bin": pi_bin,
        "node_bin": node_bin,
        "package_root": package_root,
        "package_dir": package_root / PACKAGE_REL,
    }


def collect_metadata(paths: dict[str, Path]) -> dict:
    pi_bin = paths["pi_bin"]
    node_bin = paths["node_bin"]
    package_root = paths["package_root"]
    package_dir = paths["package_dir"]
    bundle_cli = package_dir / BUNDLE_REL
    require_file(pi_bin, "reference binary")
    require_file(node_bin, "node runtime")
    for path, label in (
        (package_root / "package.json", "root package.json"),
        (package_root / "package-lock.json", "root package-lock.json"),
        (package_dir / "package.json", "coding-agent package.json"),
        (bundle_cli, "coding-agent bundle"),
    ):
        require_file(path, label)

    version_output = run_version(pi_bin, ["--version"], "reference binary")
    if version_output != EXPECTED_VERSION:
        fail(f"oracle version mismatch: expected {EXPECTED_VERSION}, got {version_output!r} at {pi_bin}")
    node_version = run_version(node_bin, ["--version"], "node runtime")

    try:
        root_pkg = json.loads((package_root / "package.json").read_text(encoding="utf-8"))
        agent_pkg = json.loads((package_dir / "package.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read package metadata: {exc}")
    if root_pkg.get("version") != EXPECTED_VERSION:
        fail(f"root package version mismatch: expected {EXPECTED_VERSION}, got {root_pkg.get('version')!r}")
    if agent_pkg.get("version") != EXPECTED_VERSION:
        fail(f"coding-agent package version mismatch: expected {EXPECTED_VERSION}, got {agent_pkg.get('version')!r}")
    if agent_pkg.get("name") != "@earendil-works/pi-coding-agent":
        fail(f"coding-agent package name mismatch: {agent_pkg.get('name')!r}")

    files = {
        "pi_bin_sha256": pi_bin,
        "node_bin_sha256": node_bin,
        "root_package_json_sha256": package_root / "package.json",
        "root_package_lock_sha256": package_root / "package-lock.json",
        "package_json_sha256": package_dir / "package.json",
        "bundle_cli_sha256": bundle_cli,
    }
    hashes = {key: sha256_file(path) for key, path in files.items()}
    store_path = ""
    if package_root.name == "pi" and package_root.parent.name == "lib":
        store_path = str(package_root.parent.parent)
    return {
        "name": "@earendil-works/pi-coding-agent",
        "version": EXPECTED_VERSION,
        "version_output": version_output,
        "node_version": node_version,
        "store_path": store_path,
        "pi_bin": str(pi_bin),
        "node_bin": str(node_bin),
        "package_root": str(package_root),
        "package_dir": str(package_dir),
        "bundle_cli": str(bundle_cli),
        "host": {"os": platform.system(), "arch": platform.machine()},
        "hashes": hashes,
    }


def load_manifest(path: Path) -> dict:
    if not path.is_file():
        fail(f"missing oracle manifest: {path}")
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"invalid oracle manifest {path}: {exc}")
    if not isinstance(manifest, dict) or manifest.get("schema") != 1:
        fail(f"unsupported oracle manifest schema in {path}")
    oracle = manifest.get("oracle")
    if not isinstance(oracle, dict) or not isinstance(oracle.get("hashes"), dict):
        fail(f"oracle manifest is incomplete: {path}")
    return manifest


def verify_manifest(path: Path, paths: dict[str, Path]) -> tuple[dict, dict]:
    manifest = load_manifest(path)
    expected = manifest["oracle"]
    actual = collect_metadata(paths)
    if expected.get("version") != actual["version"] or expected.get("version_output") != actual["version_output"]:
        fail(
            f"oracle version mismatch against manifest: manifest={expected.get('version')!r}, "
            f"actual={actual['version']!r}"
        )
    if expected.get("node_version") != actual["node_version"]:
        fail(
            f"node version mismatch against manifest: manifest={expected.get('node_version')!r}, "
            f"actual={actual['node_version']!r}"
        )
    if expected.get("host") != actual["host"]:
        fail(f"host mismatch against manifest: manifest={expected.get('host')!r}, actual={actual['host']!r}")
    hash_paths = {
        "pi_bin_sha256": actual["pi_bin"],
        "node_bin_sha256": actual["node_bin"],
        "root_package_json_sha256": str(Path(actual["package_root"]) / "package.json"),
        "root_package_lock_sha256": str(Path(actual["package_root"]) / "package-lock.json"),
        "package_json_sha256": str(Path(actual["package_dir"]) / "package.json"),
        "bundle_cli_sha256": actual["bundle_cli"],
    }
    for key in sorted(set(expected["hashes"]) | set(actual["hashes"])):
        exp = expected["hashes"].get(key)
        got = actual["hashes"].get(key)
        if exp != got:
            path = hash_paths.get(key, "unknown path")
            fail(f"oracle hash mismatch for {key} at {path}: manifest={exp!r}, actual={got!r}")
    return manifest, actual


def normalize_output(text: str, sandbox: Path) -> str:
    for variant in sorted({str(sandbox), str(sandbox.resolve())}, key=len, reverse=True):
        text = text.replace(variant, "<SANDBOX>")
    return text


def run_fixture_pass(pi_bin: Path, fixture: dict) -> str:
    commands = fixture.get("commands")
    if not isinstance(commands, list) or not commands:
        fail("fixture has no commands")
    sandbox = make_sandbox()
    try:
        env = clean_env(sandbox)
        sections = []
        for command in commands:
            name = str(command.get("name", "")).strip()
            args = command.get("args")
            if not name or not isinstance(args, list) or not all(isinstance(a, str) for a in args):
                fail(f"invalid fixture command: {command!r}")
            try:
                proc = subprocess.run(
                    [str(pi_bin), *args],
                    cwd=str(sandbox / "cwd"),
                    env=env,
                    capture_output=True,
                    timeout=120,
                )
            except subprocess.TimeoutExpired:
                fail(f"fixture command {name} timed out")
            except OSError as exc:
                fail(f"fixture command {name} failed to start: {exc}")
            stdout = normalize_output(proc.stdout.decode("utf-8", "replace"), sandbox)
            stderr = normalize_output(proc.stderr.decode("utf-8", "replace"), sandbox)
            sections.append(
                f"=== {name} ===\n"
                f"exit: {proc.returncode}\n"
                f"stdout:\n{stdout}\n"
                f"stderr:\n{stderr}\n"
            )
        return "\n".join(sections)
    finally:
        shutil.rmtree(sandbox, ignore_errors=True)


def first_diff(left: str, right: str, left_name: str, right_name: str) -> str:
    left_lines = left.splitlines()
    right_lines = right.splitlines()
    for index in range(max(len(left_lines), len(right_lines))):
        lval = left_lines[index] if index < len(left_lines) else "<missing>"
        rval = right_lines[index] if index < len(right_lines) else "<missing>"
        if lval != rval:
            return f"line {index + 1}: {left_name}={lval!r} {right_name}={rval!r}"
    return "outputs differ in trailing newline only"


def load_fixture(path: Path) -> dict:
    if not path.is_file():
        fail(f"missing probe fixture: {path}")
    try:
        fixture = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"invalid probe fixture {path}: {exc}")
    if not isinstance(fixture, dict):
        fail(f"probe fixture must be an object: {path}")
    return fixture


def write_json_atomic(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def cmd_freeze(args: argparse.Namespace) -> int:
    paths = resolve_paths(args)
    metadata = collect_metadata(paths)
    manifest = {
        "schema": 1,
        "corpus_id": DEFAULT_CORPUS_ID,
        "generator_version": GENERATOR_VERSION,
        "generation_command": "scripts/record_oracle.sh freeze",
        "oracle": metadata,
        "probe": {
            "fixture": "oracle/probes/basic.json",
            "isolation": "env -i; fresh HOME/TMPDIR/XDG per run; fixed cwd inside temp sandbox; sandbox path normalized to <SANDBOX>",
        },
    }
    out = Path(args.manifest)
    write_json_atomic(out, manifest)
    print(
        f"oracle frozen: pi {metadata['version']} node {metadata['node_version']} "
        f"{metadata['host']['os']}/{metadata['host']['arch']} -> {out}"
    )
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    manifest = load_manifest(manifest_path)
    paths = resolve_paths(args, manifest)
    manifest, actual = verify_manifest(manifest_path, paths)
    print(
        f"oracle verified: pi {actual['version']} node {actual['node_version']} "
        f"({len(actual['hashes'])} hashes) from {paths['pi_bin']}"
    )
    return 0


def cmd_record_probe(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    manifest = load_manifest(manifest_path)
    paths = resolve_paths(args, manifest)
    _, actual = verify_manifest(manifest_path, paths)
    out = Path(args.out)
    if out.exists() and not args.force:
        fail(f"probe fixture already exists: {out} (use --force only for a new manifest revision)")
    fixture = {
        "schema": 1,
        "id": args.id,
        "category": "cli",
        "oracle_version": actual["version"],
        "input_state": "empty isolated sandbox; no user config, no session, no env leakage",
        "commands": BASIC_COMMANDS,
        "normalizations": ["sandbox absolute path -> <SANDBOX>"],
    }
    fixture["expected"] = run_fixture_pass(Path(actual["pi_bin"]), fixture)
    write_json_atomic(out, fixture)
    print(f"probe recorded: {fixture['id']} ({len(fixture['expected'])} bytes) -> {out}")
    return 0


def cmd_probe(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    manifest = load_manifest(manifest_path)
    paths = resolve_paths(args, manifest)
    _, actual = verify_manifest(manifest_path, paths)
    fixture = load_fixture(Path(args.fixture))
    expected = fixture.get("expected")
    if not isinstance(expected, str) or not expected.strip():
        fail(f"probe fixture has no recorded expected output: {args.fixture}")
    pi_bin = Path(actual["pi_bin"])
    first = run_fixture_pass(pi_bin, fixture)
    second = run_fixture_pass(pi_bin, fixture)
    if first != second:
        fail(f"non-identical oracle probe runs: {first_diff(first, second, 'run1', 'run2')}")
    if first != expected:
        fail(f"oracle probe mismatch against recorded golden: {first_diff(first, expected, 'actual', 'golden')}")
    print(f"probe ok: {fixture.get('id', args.fixture)} ({len(first)} bytes, 2 identical isolated runs)")
    return 0


def cmd_selftest(args: argparse.Namespace) -> int:
    test_file = ROOT / "oracle" / "tests" / "test_oracle.py"
    if not test_file.is_file():
        fail(f"missing self-test file: {test_file}")
    proc = subprocess.run([sys.executable, str(test_file), "-v"], cwd=str(ROOT))
    return proc.returncode


def add_path_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="oracle manifest path")
    parser.add_argument("--pi-bin", default=None, help="override reference pi binary path for verification")
    parser.add_argument("--node-bin", default=None, help="override Node runtime path for verification")
    parser.add_argument("--package-root", default=None, help="override installed pi package root for verification")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_freeze = sub.add_parser("freeze", help="verify reference and write immutable oracle manifest")
    add_path_args(p_freeze)
    p_freeze.set_defaults(func=cmd_freeze)

    p_verify = sub.add_parser("verify", help="verify current oracle against the frozen manifest")
    add_path_args(p_verify)
    p_verify.set_defaults(func=cmd_verify)

    p_record = sub.add_parser("record-probe", help="record deterministic CLI probe fixture")
    add_path_args(p_record)
    p_record.add_argument("--out", default=str(DEFAULT_PROBE), help="probe fixture output path")
    p_record.add_argument("--id", default="pi-cli-basic-v1", help="fixture id")
    p_record.add_argument("--force", action="store_true", help="overwrite an existing fixture for a new manifest revision")
    p_record.set_defaults(func=cmd_record_probe)

    p_probe = sub.add_parser("probe", help="run an isolated fixture twice and compare with recorded golden")
    add_path_args(p_probe)
    p_probe.add_argument("--fixture", default=str(DEFAULT_PROBE), help="recorded probe fixture path")
    p_probe.set_defaults(func=cmd_probe)

    p_self = sub.add_parser("selftest", help="run oracle bad-path and happy-path self-tests")
    p_self.set_defaults(func=cmd_selftest)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
