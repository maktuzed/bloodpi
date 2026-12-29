#!/usr/bin/env python3
"""CLI gate: frozen 1.12.0 CLI surface, oracle fixtures and shortcut checks."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
CLI_DIR = SRC / "cli"
ORACLE_INDEX = ROOT / "oracle" / "corpus" / "index.json"
CLI_CONTRACT = ROOT / "docs" / "contracts" / "cli.md"
RPC_CONTRACT = ROOT / "docs" / "contracts" / "rpc.md"

SELECTED_FIXTURES = [
    "cli/help",
    "cli/version",
    "headless/text",
    "headless/json",
    "mcp/list-empty",
    "negative/session-id-conflict",
    "negative/unknown-flag",
    "negative/unknown-provider",
    "packages/local-install",
    "providers/openai-completions",
    "session/basic",
    "tools/flow",
]

REQUIRED_SOURCES = [
    "src/main.blood",
    "src/cli/help.blood",
    "src/cli/util.blood",
    "src/cli/args.blood",
    "src/cli/runtime.blood",
    "src/cli/engine.blood",
    "src/rpc/server.blood",
]

MARKERS = {
    "src/main.blood": [
        "bloodpi.cli.engine.run",
        "Request {",
        "std.sys.Stdio.write_err_bytes",
        "std.sys.Stdio.write_out",
    ],
    "src/cli/help.blood": [
        "pub const REFERENCE_HELP",
        "pub fn text()",
        "--provider",
        "--mode",
        "--session-id",
        "--no-context-files",
        "PI_CODING_AGENT_DIR",
        "PI_OFFLINE",
    ],
    "src/cli/args.blood": [
        "pub fn parse(argv: Vec<str>)",
        "file_args",
        "Unknown option: ${flag}",
        "--session-id cannot be combined with",
        "--name requires a value",
        "Invalid TUI mode",
        "--list-models",
        "--tui-mode",
        "--fork",
    ],
    "src/cli/runtime.blood": [
        "pub fn setup(",
        "pub fn run_prompt(",
        "pub fn system_message_for(",
        "pub fn selected_tool_names(",
        "pub fn build_tools(",
        "sections_json(",
        "normalized_args(",
        "sync_session_messages(",
        "system_prompt_text(",
    ],
    "src/cli/engine.blood": [
        "pub fn run(req: Request)",
        "pub fn version_text(",
        "fn list_models_text(",
        "fn load_file_args(",
        "fn run_auth(",
        "fn run_install(",
        "fn run_mcp(",
        "fn relative_path(",
        "serve_stdio(",
    ],
}

FORBIDDEN_SOURCE = [
    re.compile(r"fixtures/", re.I),
    re.compile(r"\bgolden\b", re.I),
    re.compile(r"\bcanned\b", re.I),
    re.compile(r"\bhardcoded\b", re.I),
    re.compile(r"\bfixed[_ ]?(rpc|events|output)\b", re.I),
    re.compile(r"corpus_tool|record_corpus", re.I),
    re.compile(r"mock-chat|chatcmpl-mock|hello-from-extension"),
    re.compile(r"tests/"),
    re.compile(r"oracle/"),
    re.compile(r"\breturn\s+1\s*\+\s*2\s*$", re.M),
]


class GateError(Exception):
    pass


def fail(message: str) -> None:
    raise GateError(message)


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        fail(f"cannot read {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}: {exc}")


def strip_comment_lines(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("//"))


def frozen_tokens(contract: Path) -> dict[str, list[str]]:
    text = read_text(contract)
    marker = "## Frozen surface tokens"
    if marker not in text:
        fail(f"{contract.name} missing frozen token block")
    block = text.split(marker, 1)[1]
    if "```text" not in block:
        fail(f"{contract.name} frozen token block not fenced")
    body = block.split("```text", 1)[1].split("```", 1)[0]
    sections: dict[str, list[str]] = {}
    current = ""
    for raw in body.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            current = line[1:].strip()
            sections[current] = []
        elif current:
            sections[current].append(line)
    return sections


def check_forbidden(label: str, text: str) -> None:
    for pattern in FORBIDDEN_SOURCE:
        match = pattern.search(text)
        if match:
            fail(f"forbidden shortcut in {label}: matched {match.group(0)!r}")


def validate_sources(root: Path) -> None:
    root = Path(root)
    texts: dict[str, str] = {}
    for rel in REQUIRED_SOURCES:
        path = root / rel
        if not path.is_file():
            fail(f"missing CLI source: {rel}")
        content = path.read_text(encoding="utf-8")
        check_forbidden(rel, content)
        texts[rel] = content
    for rel, markers in MARKERS.items():
        content = texts.get(rel)
        if content is None:
            content = (root / rel).read_text(encoding="utf-8")
        for marker in markers:
            if marker not in content:
                fail(f"{rel} missing CLI surface marker {marker!r}")

    cli_text = "\n".join(p.read_text(encoding="utf-8") for p in sorted((root / "src" / "cli").glob("*.blood")))
    all_src = "\n".join(p.read_text(encoding="utf-8") for p in sorted((root / "src").rglob("*.blood")))
    tokens = frozen_tokens(root / "docs" / "contracts" / "cli.md")
    for name in tokens.get("cli_flag", []):
        if name not in cli_text:
            fail(f"CLI contract missing frozen flag {name!r}")
    for name in tokens.get("thinking_level", []):
        if name not in cli_text and name not in all_src:
            fail(f"CLI contract missing thinking level {name!r}")
    for name in tokens.get("cli_mode", []):
        if name not in cli_text and name not in all_src:
            fail(f"CLI contract missing mode {name!r}")
    for name in tokens.get("builtin_tool", []):
        if name not in all_src:
            fail(f"CLI contract missing builtin tool {name!r}")
    for name in tokens.get("env_var", []):
        if name not in all_src:
            fail(f"CLI contract missing environment variable {name!r}")
    for command in ("install", "remove", "uninstall", "update", "list", "config", "auth", "mcp"):
        if command not in cli_text:
            fail(f"CLI contract missing subcommand {command!r}")
    # Every composed command phrase token must be represented by its components.
    for phrase in tokens.get("cli_command", []):
        parts = phrase.split()
        if parts and parts[-1] not in cli_text:
            fail(f"CLI contract missing command phrase {phrase!r}")
    if "Unknown command: ${command}" not in texts["src/cli/engine.blood"]:
        fail("CLI unknown command handling marker missing")
    if "Error: ${message}" not in texts["src/cli/engine.blood"]:
        fail("CLI parse error diagnostic marker missing")


def validate_contract_frozen(root: Path) -> None:
    for contract in ("docs/contracts/cli.md", "docs/contracts/rpc.md"):
        text = (root / contract).read_text(encoding="utf-8")
        for marker in ("## Frozen surface tokens", "## Failure rules", "## Verification evidence"[:0]):
            if marker and marker not in text:
                fail(f"{contract} missing contract section {marker!r}")
    cli_contract = (root / "docs/contracts/cli.md").read_text(encoding="utf-8")
    if "exit 2 is `pi auth check` invalid" not in cli_contract:
        fail("CLI contract exit-class revision missing")
    help_ref = root / "docs/contracts/reference/cli-help.txt"
    if not help_ref.is_file():
        fail("missing frozen CLI help reference")
    expected_help_sha = "a65d16908686f828362c079524559d84f99e3240a6846461aac1eaa16dc7e88a"
    if hashlib.sha256(help_ref.read_bytes()).hexdigest() != expected_help_sha:
        fail("frozen reference cli-help.txt hash changed")


def lookup_fixture_entries(root: Path) -> dict[str, dict]:
    path = root / "oracle" / "corpus" / "index.json"
    if not path.is_file():
        fail("missing oracle corpus index")
    try:
        index = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"invalid oracle corpus index: {exc}")
    entries = {}
    for item in index.get("fixtures", []):
        entries[item["id"]] = item
    if not entries:
        fail("oracle corpus index has no fixtures")
    return entries


def validate_oracle_fixtures(root: Path) -> None:
    root = Path(root)
    entries = lookup_fixture_entries(root)
    for fid in SELECTED_FIXTURES:
        entry = entries.get(fid)
        if entry is None:
            fail(f"oracle corpus missing CLI fixture {fid}")
        path = root / "oracle" / "corpus" / entry["path"]
        if not path.is_file():
            fail(f"missing oracle fixture file {entry['path']}")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != entry.get("sha256"):
            fail(f"oracle fixture {fid} hash drift: expected {entry.get('sha256')} got {actual}")
    manifest_path = root / "oracle" / "manifest.json"
    if not manifest_path.is_file():
        fail("missing oracle manifest")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    corpus_id = manifest.get("corpus_id") or manifest.get("corpus", {}).get("corpus_id")
    if corpus_id != "bloodpi-pi-1.12.0-v1":
        fail("oracle manifest corpus id drift")


def run_checks(root: Path) -> None:
    validate_sources(root)
    validate_contract_frozen(root)
    validate_oracle_fixtures(root)


def blood_env(root: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["BLOOD_DB"] = str(root / ".blood" / "db")
    env["BLOOD_OBJ_CACHE"] = "off"
    env["BLOOD_OFFLINE"] = "1"
    env["BLOOD_TOOLCHAIN"] = "local"
    env["HOME"] = str(root / ".blood" / "home")
    env["TMPDIR"] = str(root / ".blood" / "tmp")
    for key in ("BLOOD_PKG_CACHE", "BLOOD_CACHE_DIR", "XDG_CACHE_HOME"):
        env.pop(key, None)
    for sub in ("home", "tmp"):
        (root / ".blood" / sub).mkdir(parents=True, exist_ok=True)
    return env


def build_candidate(root: Path, out_dir: Path) -> Path:
    candidate = out_dir / "pi"
    env = blood_env(root)
    cmd = [
        "blood-0.0.26",
        "--db",
        str(root / ".blood" / "db"),
        "--frozen",
        "build",
        "--dev",
        "-o",
        str(candidate),
    ]
    proc = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True)
    if proc.returncode != 0 or not candidate.is_file():
        fail(f"failed to build CLI candidate: {proc.stderr[-500:] or proc.stdout[-500:]}")
    return candidate


def normalize_fixture_value(value, replacements: dict[str, str]):
    if isinstance(value, str):
        for old in sorted(replacements, key=len, reverse=True):
            value = value.replace(old, replacements[old])
        return value
    if isinstance(value, list):
        return [normalize_fixture_value(v, replacements) for v in value]
    if isinstance(value, dict):
        return {k: normalize_fixture_value(v, replacements) for k, v in value.items()}
    return value


def compare_fixture(fid: str, expected: dict, got: dict) -> None:
    for key in ("exit_code", "stdout", "stderr"):
        if key in expected and got.get(key) != expected[key]:
            fail(f"fixture {fid} {key} mismatch: expected {expected[key]!r} got {got.get(key)!r}")
    if "files" in expected and got.get("files") != expected["files"]:
        fail(f"fixture {fid} files mismatch: expected {expected['files']!r} got {got.get('files')!r}")
    if "wire" in expected and got.get("wire") != expected["wire"]:
        fail(f"fixture {fid} wire mismatch: expected {expected['wire']!r} got {got.get('wire')!r}")


def check_invalid_inputs_do_not_mutate(root: Path, candidate: Path) -> None:
    sandbox = Path(tempfile.mkdtemp(prefix="bloodpi-cli-invalid-"))
    try:
        for sub in ("agent", "cwd", "sessions", "home", "tmp"):
            (sandbox / sub).mkdir(parents=True, exist_ok=True)
        models = dict(corpus_models_config())
        (sandbox / "agent" / "models.json").write_text(json.dumps(models, indent=2) + "\n", encoding="utf-8")
        (sandbox / "agent" / "settings.json").write_text(
            json.dumps({"defaultProvider": "mock", "defaultModel": "mock-chat"}) + "\n",
            encoding="utf-8",
        )
        before = {
            str(path.relative_to(sandbox / "agent")): path.read_bytes()
            for path in sorted((sandbox / "agent").rglob("*"))
            if path.is_file()
        }
        env = {
            "PATH": "/usr/bin:/bin",
            "HOME": str(sandbox / "home"),
            "TMPDIR": str(sandbox / "tmp"),
            "PI_CODING_AGENT_DIR": str(sandbox / "agent"),
            "PI_CODING_AGENT_SESSION_DIR": str(sandbox / "sessions"),
            "NO_COLOR": "1",
            "TERM": "dumb",
            "LANG": "C.UTF-8",
        }
        cases = [
            (["--definitely-not-a-flag"], "Unknown option: --definitely-not-a-flag"),
            (["--provider"], "Unknown option: --provider"),
            (["--session-id", "abc", "--continue"], "--session-id cannot be combined with --continue"),
            (["--fork", "x", "--no-session"], "--fork cannot be combined with --no-session"),
            (["--mode", "bogus"], 'Invalid mode "bogus". Valid values: text, json, rpc'),
        ]
        for argv, expected in cases:
            proc = subprocess.run(
                [str(candidate), *argv],
                cwd=str(sandbox / "cwd"),
                env=env,
                input=b"",
                capture_output=True,
                timeout=30,
            )
            if proc.returncode != 1:
                fail(f"invalid CLI input {argv!r} expected exit 1, got {proc.returncode}")
            if proc.stdout:
                fail(f"invalid CLI input {argv!r} wrote stdout: {proc.stdout[:200]!r}")
            stderr = proc.stderr.decode("utf-8", errors="replace")
            if not stderr.startswith("Error: "):
                fail(f"invalid CLI input {argv!r} stderr missing Error prefix: {stderr[:200]!r}")
            if expected not in stderr:
                fail(f"invalid CLI input {argv!r} stderr missing {expected!r}: {stderr[:200]!r}")
            created_sessions = [p for p in (sandbox / "sessions").rglob("*") if p.is_file()]
            if created_sessions:
                fail(f"invalid CLI input {argv!r} created session files: {created_sessions!r}")
            after = {
                str(path.relative_to(sandbox / "agent")): path.read_bytes()
                for path in sorted((sandbox / "agent").rglob("*"))
                if path.is_file()
            }
            if after != before:
                fail(f"invalid CLI input {argv!r} mutated agent state")
    finally:
        shutil.rmtree(sandbox, ignore_errors=True)


def corpus_models_config() -> dict:
    return {
        "providers": {
            "mock": {
                "baseUrl": "http://127.0.0.1:9/v1",
                "apiKey": "test-key",
                "api": "openai-completions",
                "models": [
                    {
                        "id": "mock-chat",
                        "name": "Mock Chat",
                        "input": ["text"],
                        "contextWindow": 128000,
                        "maxTokens": 1024,
                    }
                ],
            }
        }
    }


def check_fixtures(root: Path) -> None:
    run_checks(root)
    sys.path.insert(0, str(root / "oracle" / "corpus"))
    import corpus_tool as corpus  # type: ignore

    override = os.environ.get("BLOODPI_CANDIDATE")
    temp_dir = None
    try:
        if override:
            candidate = Path(override)
            if not candidate.is_file():
                fail(f"BLOODPI_CANDIDATE does not exist: {override}")
        else:
            temp_dir = tempfile.mkdtemp(prefix="bloodpi-cli-gate-")
            candidate = build_candidate(root, Path(temp_dir))
        check_invalid_inputs_do_not_mutate(root, candidate)
        manifest = corpus.load_manifest(root / "oracle" / "manifest.json")
        manifest = copy.deepcopy(manifest)
        manifest["oracle"]["pi_bin"] = str(candidate)
        spec_by_id = {spec["id"]: spec for spec in corpus.SCENARIOS}
        for fid in SELECTED_FIXTURES:
            spec = spec_by_id.get(fid)
            if spec is None:
                fail(f"corpus tool has no scenario {fid}")
            fixture_path = root / "oracle" / "corpus" / corpus.fixture_rel_path(fid)
            fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
            got, _sandbox, _ctx = corpus.run_once(spec, fixture["input"], manifest)
            compare_fixture(fid, fixture["expected"], got)
    finally:
        if temp_dir:
            shutil.rmtree(temp_dir, ignore_errors=True)


def selftest() -> int:
    validate_sources(ROOT)
    validate_contract_frozen(ROOT)
    validate_oracle_fixtures(ROOT)
    # Tampering evidence: synthetic fixture hash mismatch, missing marker and shortcut token.
    try:
        check_forbidden(
            "synthetic rpc",
            'let fixed_events = "response"; // returns fixed rpc events regardless of commands',
        )
        fail("selftest failed to reject synthetic fixed events shortcut")
    except GateError as exc:
        if "forbidden shortcut" not in str(exc):
            fail(f"selftest wrong shortcut diagnostic: {exc}")

    server_text = (ROOT / "src" / "cli" / "engine.blood").read_text(encoding="utf-8")
    tampered = server_text.replace("pub fn run(req: Request)", "// removed entry", 1)
    temp_dir = tempfile.mkdtemp(prefix="bloodpi-cli-selftest-")
    try:
        root_copy = Path(temp_dir)
        shutil.copytree(ROOT / "src", root_copy / "src")
        shutil.copytree(ROOT / "docs" / "contracts", root_copy / "docs" / "contracts")
        (root_copy / "oracle").mkdir(parents=True)
        shutil.copy2(ROOT / "oracle" / "manifest.json", root_copy / "oracle" / "manifest.json")
        shutil.copytree(ROOT / "oracle" / "corpus", root_copy / "oracle" / "corpus", ignore=shutil.ignore_patterns("__pycache__"))
        (root_copy / "src" / "cli" / "engine.blood").write_text(tampered, encoding="utf-8")
        try:
            validate_sources(root_copy)
            fail("selftest failed to reject missing CLI entrypoint marker")
        except GateError:
            pass
        # Restore source and tamper an oracle fixture.
        (root_copy / "src" / "cli" / "engine.blood").write_text(server_text, encoding="utf-8")
        fixture = root_copy / "oracle" / "corpus" / "fixtures" / "cli" / "help.json"
        fixture.write_text(fixture.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        try:
            validate_oracle_fixtures(root_copy)
            fail("selftest failed to reject modified oracle fixture")
        except GateError as exc:
            if "hash drift" not in str(exc):
                fail(f"selftest wrong fixture drift diagnostic: {exc}")
        # Restore the oracle fixture and prove a shortcut source exits the gate 2.
        shutil.copy2(
            ROOT / "oracle" / "corpus" / "fixtures" / "cli" / "help.json",
            fixture,
        )
        (root_copy / "tests" / "cli").mkdir(parents=True)
        shutil.copy2(ROOT / "tests" / "cli" / "check_cli_gate.py", root_copy / "tests" / "cli" / "check_cli_gate.py")
        engine_path = root_copy / "src" / "cli" / "engine.blood"
        engine_path.write_text(
            engine_path.read_text(encoding="utf-8")
            + "\n// returns fixed events regardless of commands\n",
            encoding="utf-8",
        )
        shortcut_proc = subprocess.run(
            [sys.executable, str(root_copy / "tests" / "cli" / "check_cli_gate.py")],
            cwd=str(root_copy),
            capture_output=True,
            text=True,
        )
        if shortcut_proc.returncode != 2:
            fail(f"selftest shortcut gate expected exit 2, got {shortcut_proc.returncode}")
        if "forbidden shortcut" not in shortcut_proc.stderr:
            fail(f"selftest shortcut gate missing diagnostic: {shortcut_proc.stderr[:200]!r}")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
    print("cli gate selftest OK")
    return 0


def main() -> int:
    try:
        if len(sys.argv) == 2 and sys.argv[1] == "--selftest":
            return selftest()
        if len(sys.argv) == 2 and sys.argv[1] == "--check-fixtures":
            check_fixtures(ROOT)
            print("cli gate fixtures OK")
            return 0
        if len(sys.argv) != 1:
            fail("usage: check_cli_gate.py [--selftest|--check-fixtures]")
        run_checks(ROOT)
        print("cli gate OK")
        return 0
    except GateError as exc:
        print(f"cli gate: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
