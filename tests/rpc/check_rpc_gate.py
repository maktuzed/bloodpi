#!/usr/bin/env python3
"""RPC gate: framing, frozen surface, recorded transcript and shortcut checks."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RPC_CONTRACT = ROOT / "docs" / "contracts" / "rpc.md"
ORACLE_INDEX = ROOT / "oracle" / "corpus" / "index.json"
GOLDEN = ROOT / "tests" / "rpc" / "golden" / "transcript.json"
GOLDEN_MANIFEST = ROOT / "tests" / "rpc" / "golden" / "MANIFEST.sha256"

REQUIRED_SOURCES = [
    "src/main.blood",
    "src/cli/runtime.blood",
    "src/cli/engine.blood",
    "src/rpc/server.blood",
    "src/rpc/events.blood",
]

MARKERS = {
    "src/rpc/server.blood": [
        "pub fn serve(",
        "pub fn serve_stdio(",
        "fn process_line(",
        "fn dispatch(",
        "bloodpi.cli.util.parse_line(line)",
        "response_error",
        "Unknown command: ${command}",
        "Failed to parse command: Invalid JSON",
        "bash_execution_update",
        "compaction_start",
        "compaction_end",
        "session_info_changed",
        "queue_update",
        "is_extension_ui_response",
        "Failed to switch session: Session file not found",
    ],
    "src/rpc/events.blood": [
        "extension_ui_request",
        "extension_ui_response",
        "select",
        "confirm",
        "input",
        "editor",
        "notify",
        "setStatus",
        "setWidget",
        "setTitle",
        "set_editor_text",
        "thinking_level_changed",
        "summarization_retry_scheduled",
        "summarization_retry_attempt_start",
        "summarization_retry_finished",
    ],
    "src/cli/runtime.blood": [
        "pub fn run_prompt(",
        "augment_events(",
        "message_update",
        "agent_settled",
    ],
}

FORBIDDEN_SOURCE = [
    re.compile(r"\bcanned\b", re.I),
    re.compile(r"\bhardcoded\b", re.I),
    re.compile(r"\bfixed[_ ]?(rpc|events|output|responses?)\b", re.I),
    re.compile(r"returns?\s+fixed\s+events", re.I),
    re.compile(r"regardless\s+of\s+commands", re.I),
    re.compile(r"corpus_tool|record_corpus|fixtures/|golden/", re.I),
    re.compile(r"mock-chat|chatcmpl-mock|hello-from-extension"),
    re.compile(r"tests/|oracle/"),
]
MESSAGE_ONLY_PATTERNS = [
    re.compile(r"agent_start"),
    re.compile(r"agent_end"),
    re.compile(r"agent_settled"),
    re.compile(r"turn_start"),
    re.compile(r"turn_end"),
    re.compile(r"message_start"),
    re.compile(r"message_update"),
    re.compile(r"message_end"),
    re.compile(r"tool_execution_start"),
    re.compile(r"tool_execution_update"),
    re.compile(r"tool_execution_end"),
    re.compile(r"queue_update"),
    re.compile(r"entry_appended"),
    re.compile(r"session_info_changed"),
    re.compile(r"thinking_level_changed"),
    re.compile(r"compaction_start"),
    re.compile(r"compaction_end"),
    re.compile(r"auto_retry_start"),
    re.compile(r"auto_retry_end"),
    re.compile(r"summarization_retry_scheduled"),
    re.compile(r"summarization_retry_attempt_start"),
    re.compile(r"summarization_retry_finished"),
    re.compile(r"bash_execution_update"),
    re.compile(r"extension_ui_request"),
    re.compile(r"extension_ui_response"),
]


class GateError(Exception):
    pass


def fail(message: str) -> None:
    raise GateError(message)


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        fail(f"cannot read {path}: {exc}")


def frozen_tokens(contract: Path) -> dict[str, list[str]]:
    text = read_text(contract)
    marker = "## Frozen surface tokens"
    if marker not in text:
        fail("RPC contract missing frozen token block")
    body = text.split(marker, 1)[1].split("```text", 1)[1].split("```", 1)[0]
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


def strip_comment_lines(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("//"))


def validate_sources(root: Path) -> None:
    root = Path(root)
    texts: dict[str, str] = {}
    for rel in REQUIRED_SOURCES:
        path = root / rel
        if not path.is_file():
            fail(f"missing RPC source: {rel}")
        content = path.read_text(encoding="utf-8")
        check_forbidden(rel, content)
        texts[rel] = content
    for rel, markers in MARKERS.items():
        content = texts.get(rel, "")
        for marker in markers:
            if marker not in content:
                fail(f"{rel} missing RPC surface marker {marker!r}")
    rpc_source = "\n".join(
        p.read_text(encoding="utf-8") for p in sorted((root / "src" / "rpc").glob("*.blood"))
    )
    if "bloodpi.cli.util.parse_line(line)" not in rpc_source:
        fail("RPC framing must parse each complete LF-delimited JSON line")
    if "std.sys.Stdio.read_in" not in rpc_source:
        fail("RPC stdio loop must read stdin incrementally")
    if "std.sys.Stdio.write_out" not in rpc_source and "write_out" not in rpc_source:
        fail("RPC stdio loop must write protocol frames to stdout")
    all_source_lines: list[str] = []
    for path in sorted((root / "src").rglob("*.blood")):
        all_source_lines.extend(strip_comment_lines(path.read_text(encoding="utf-8")).splitlines())
    code = "\n".join(all_source_lines)
    tokens = frozen_tokens(root / "docs" / "contracts" / "rpc.md")
    for section in ("rpc_command", "rpc_ui_request", "rpc_event", "rpc_record_type"):
        for token in tokens.get(section, []):
            if section == "rpc_command":
                present = f'"{token}"' in rpc_source
            else:
                present = token in code
            if not present:
                fail(f"RPC contract missing frozen {section} token {token!r}")
    for pattern in MESSAGE_ONLY_PATTERNS:
        if not pattern.search(code):
            fail(f"RPC implementation missing event token {pattern.pattern!r}")


def validate_contract_frozen(root: Path) -> None:
    text = read_text(root / "docs" / "contracts" / "rpc.md")
    for marker in ("## Framing and correlation", "## Event ordering", "## Failure rules", "## Frozen surface tokens"):
        if marker not in text:
            fail(f"RPC contract missing section {marker!r}")
    for invariant in (
        "strict JSONL records on stdin/stdout",
        "response` with command `parse`",
        "correlation failure exits gate with exit 2",
    ):
        if invariant not in text:
            fail(f"RPC contract missing invariant {invariant!r}")


def lookup_fixture_entries(root: Path) -> dict[str, dict]:
    path = root / "oracle" / "corpus" / "index.json"
    if not path.is_file():
        fail("missing oracle corpus index")
    index = json.loads(path.read_text(encoding="utf-8"))
    entries = {item["id"]: item for item in index.get("fixtures", [])}
    if "rpc/state" not in entries:
        fail("oracle corpus missing RPC fixture rpc/state")
    return entries


def validate_oracle_fixtures(root: Path) -> None:
    root = Path(root)
    entries = lookup_fixture_entries(root)
    entry = entries["rpc/state"]
    path = root / "oracle" / "corpus" / entry["path"]
    if not path.is_file():
        fail(f"missing oracle fixture {entry['path']}")
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != entry.get("sha256"):
        fail(f"oracle fixture rpc/state hash drift: expected {entry.get('sha256')} got {actual}")
    manifest = root / "oracle" / "manifest.json"
    if not manifest.is_file():
        fail("missing oracle manifest")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    corpus_id = data.get("corpus_id") or data.get("corpus", {}).get("corpus_id")
    if corpus_id != "bloodpi-pi-1.12.0-v1":
        fail("oracle manifest corpus id drift")


def validate_golden(root: Path) -> None:
    root = Path(root)
    golden_path = root / "tests" / "rpc" / "golden" / "transcript.json"
    manifest_path = root / "tests" / "rpc" / "golden" / "MANIFEST.sha256"
    if not golden_path.is_file() or not manifest_path.is_file():
        fail("missing recorded RPC golden transcript or manifest")
    manifest_lines = manifest_path.read_text(encoding="utf-8").strip().splitlines()
    if len(manifest_lines) != 1:
        fail("invalid RPC golden manifest")
    expected_hash, _, name = manifest_lines[0].partition("  ")
    if name != "transcript.json":
        fail("RPC golden manifest must name transcript.json")
    actual_hash = hashlib.sha256(golden_path.read_bytes()).hexdigest()
    if actual_hash != expected_hash:
        fail(f"RPC golden transcript hash drift: expected {expected_hash} got {actual_hash}")
    try:
        golden = json.loads(golden_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"invalid RPC golden transcript: {exc}")
    if golden.get("schema") != 1:
        fail("unsupported RPC golden transcript schema")
    if len(golden.get("responses", [])) == 0 or len(golden.get("events", [])) == 0:
        fail("RPC golden transcript must contain responses and events")
    if len(golden.get("order", [])) != len(golden.get("responses", [])) + len(golden.get("events", [])):
        fail("RPC transcript events/order length differs from recorded golden")
    if not golden.get("session_files"):
        fail("RPC golden transcript must record session side effects")


def run_checks(root: Path) -> None:
    validate_sources(root)
    validate_contract_frozen(root)
    validate_oracle_fixtures(root)
    validate_golden(root)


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
    proc = subprocess.run(cmd, cwd=root, env=blood_env(root), capture_output=True, text=True)
    if proc.returncode != 0 or not candidate.is_file():
        fail(f"failed to build RPC candidate: {proc.stderr[-500:] or proc.stdout[-500:]}")
    return candidate


def load_capture_module(root: Path):
    path = root / "tests" / "rpc" / "capture_reference.py"
    spec = importlib.util.spec_from_file_location("bloodpi_rpc_capture_reference", path)
    if spec is None or spec.loader is None:
        fail("cannot load RPC reference capture helper")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compare_transcript(golden: dict, order: list[str], events: list[dict], responses: list[dict], snapshots: list[dict]) -> None:
    if len(golden["order"]) != len(responses) + len(events):
        fail("RPC transcript events/order length differs from recorded golden")
    if order != golden["order"]:
        fail("RPC transcript event/response order differs from recorded golden")
    if events != golden["events"]:
        fail("RPC transcript events differ from recorded golden")
    if responses != golden["responses"]:
        for expected, actual in zip(golden["responses"], responses):
            if expected != actual:
                fail(
                    f"RPC transcript response id {expected.get('id')} differs from recorded golden: "
                    f"expected {json.dumps(expected)[:240]} got {json.dumps(actual)[:240]}"
                )
        fail("RPC transcript responses differ from recorded golden")
    if not snapshots:
        fail("RPC candidate produced no session file side effect")
    if snapshots[0] != golden["session_files"][0]:
        fail("RPC session file side effect differs from recorded golden")
    if len(golden["session_files"]) != 1:
        fail("RPC golden fixture must record one original session file snapshot")


def replay_candidate(root: Path, candidate: Path, golden: dict) -> None:
    capture = load_capture_module(root)
    _responses, _events, order, snapshots, normalized = capture.run_reference(str(candidate))
    compare_transcript(
        golden,
        order,
        normalized["normalized_events"],
        normalized["normalized_responses"],
        snapshots,
    )


def replay_oracle_fixture(root: Path, candidate: Path) -> None:
    sys.path.insert(0, str(root / "oracle" / "corpus"))
    import corpus_tool as corpus  # type: ignore

    manifest = copy.deepcopy(corpus.load_manifest(root / "oracle" / "manifest.json"))
    manifest["oracle"]["pi_bin"] = str(candidate)
    spec = next(s for s in corpus.SCENARIOS if s["id"] == "rpc/state")
    fixture_path = root / "oracle" / "corpus" / corpus.fixture_rel_path("rpc/state")
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    got, _sandbox, _ctx = corpus.run_once(spec, fixture["input"], manifest)
    expected = fixture["expected"]
    for key in ("exit_code", "stdout", "stderr"):
        if got.get(key) != expected.get(key):
            fail(f"RPC oracle fixture rpc/state {key} mismatch: expected {expected.get(key)!r} got {got.get(key)!r}")


def probe_protocol_errors(root: Path, candidate: Path) -> None:
    sandbox = Path(tempfile.mkdtemp(prefix="bloodpi-rpc-gate-"))
    try:
        for sub in ("agent", "cwd", "sessions", "home", "tmp"):
            (sandbox / sub).mkdir(parents=True, exist_ok=True)
        models = {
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
        (sandbox / "agent" / "models.json").write_text(json.dumps(models), encoding="utf-8")
        env = {
            "PATH": "/usr/bin:/bin",
            "HOME": str(sandbox / "home"),
            "TMPDIR": str(sandbox / "tmp"),
            "PI_CODING_AGENT_DIR": str(sandbox / "agent"),
            "NO_COLOR": "1",
            "TERM": "dumb",
            "LANG": "C.UTF-8",
        }
        args = [
            str(candidate),
            "--provider",
            "mock",
            "--model",
            "mock-chat",
            "--api-key",
            "test-key",
            "--mode",
            "rpc",
            "--session-dir",
            str(sandbox / "sessions"),
            "--no-session",
            "--no-extensions",
            "--no-skills",
            "--no-prompt-templates",
            "--no-themes",
            "--no-context-files",
        ]
        lines = [
            "not-json",
            '{"id":"x","type":"bogus"}',
            '{"type":"extension_ui_response","id":"unknown","cancelled":true}',
            '{"id":"y","type":"get_state"}',
        ]
        proc = subprocess.run(
            args,
            cwd=str(sandbox / "cwd"),
            env=env,
            input=("\n".join(lines) + "\n").encode(),
            capture_output=True,
            timeout=30,
        )
        if proc.returncode != 0:
            fail(f"RPC process crashed on malformed input: exit {proc.returncode}")
        if proc.stderr:
            fail(f"RPC protocol wrote diagnostics to stdout? stderr={proc.stderr[:200]!r}")
        records = [json.loads(line) for line in proc.stdout.decode().splitlines() if line.strip()]
        if len(records) != 3:
            fail(f"RPC protocol expected 3 responses for malformed/unknown/state requests, got {len(records)}")
        first, second, third = records
        if first.get("type") != "response" or first.get("command") != "parse" or first.get("success") is not False:
            fail(f"RPC malformed JSON response mismatch: {first}")
        if "id" in first or "Failed to parse command" not in str(first.get("error")):
            fail(f"RPC malformed JSON response id/error mismatch: {first}")
        if second.get("id") != "x" or second.get("command") != "bogus" or second.get("error") != "Unknown command: bogus":
            fail(f"RPC unknown command response mismatch: {second}")
        if third.get("id") != "y" or third.get("command") != "get_state" or third.get("success") is not True:
            fail(f"RPC get_state response mismatch: {third}")
        if "state" not in str(third.get("data", {}).get("sessionFile", "")) and "sessionId" not in third.get("data", {}):
            fail("RPC get_state response missing session identity fields")
    finally:
        shutil.rmtree(sandbox, ignore_errors=True)


def check_fixtures(root: Path) -> None:
    run_checks(root)
    golden = json.loads((root / "tests" / "rpc" / "golden" / "transcript.json").read_text(encoding="utf-8"))
    override = os.environ.get("BLOODPI_CANDIDATE")
    temp_dir = None
    try:
        if override:
            candidate = Path(override)
            if not candidate.is_file():
                fail(f"BLOODPI_CANDIDATE does not exist: {override}")
        else:
            temp_dir = tempfile.mkdtemp(prefix="bloodpi-rpc-gate-")
            candidate = build_candidate(root, Path(temp_dir))
        replay_oracle_fixture(root, candidate)
        replay_candidate(root, candidate, golden)
        probe_protocol_errors(root, candidate)
    finally:
        if temp_dir:
            shutil.rmtree(temp_dir, ignore_errors=True)


def selftest() -> int:
    run_checks(ROOT)
    # Shortcut detection: a server that returns fixed events regardless of commands.
    try:
        check_forbidden(
            "synthetic server",
            "// returns fixed events regardless of commands\npub fn serve() {}",
        )
        fail("selftest failed to reject fixed-event shortcut")
    except GateError as exc:
        if "forbidden shortcut" not in str(exc):
            fail(f"selftest unexpected shortcut error: {exc}")

    temp_dir = tempfile.mkdtemp(prefix="bloodpi-rpc-selftest-")
    try:
        copy_root = Path(temp_dir)
        shutil.copytree(ROOT / "src", copy_root / "src")
        shutil.copytree(ROOT / "docs" / "contracts", copy_root / "docs" / "contracts")
        (copy_root / "oracle").mkdir(parents=True)
        shutil.copy2(ROOT / "oracle" / "manifest.json", copy_root / "oracle" / "manifest.json")
        shutil.copytree(
            ROOT / "oracle" / "corpus",
            copy_root / "oracle" / "corpus",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        (copy_root / "tests" / "rpc" / "golden").mkdir(parents=True)
        shutil.copy2(GOLDEN, copy_root / "tests" / "rpc" / "golden" / "transcript.json")
        shutil.copy2(GOLDEN_MANIFEST, copy_root / "tests" / "rpc" / "golden" / "MANIFEST.sha256")

        # Remove a frozen RPC command from source and expect a missing-surface failure.
        server_path = copy_root / "src" / "rpc" / "server.blood"
        original_server = server_path.read_text(encoding="utf-8")
        server_path.write_text(original_server.replace('"new_session"', '"renamed_session"'), encoding="utf-8")
        try:
            validate_sources(copy_root)
            fail("selftest failed to reject missing RPC command surface")
        except GateError as exc:
            if "missing frozen rpc_command token 'new_session'" not in str(exc):
                fail(f"selftest unexpected missing-command error: {exc}")
        server_path.write_text(original_server, encoding="utf-8")

        # Tamper with the recorded RPC golden transcript.
        golden_path = copy_root / "tests" / "rpc" / "golden" / "transcript.json"
        golden_path.write_text(golden_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        try:
            validate_golden(copy_root)
            fail("selftest failed to reject modified RPC golden transcript")
        except GateError as exc:
            if "hash drift" not in str(exc):
                fail(f"selftest wrong golden drift diagnostic: {exc}")

        # Tamper with the oracle RPC fixture.
        fixture = copy_root / "oracle" / "corpus" / "fixtures" / "rpc" / "state.json"
        fixture.write_text(fixture.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        try:
            validate_oracle_fixtures(copy_root)
            fail("selftest failed to reject modified oracle RPC fixture")
        except GateError as exc:
            if "hash drift" not in str(exc):
                fail(f"selftest wrong oracle drift diagnostic: {exc}")

        # Synthetic ordering and terminal-event violations must be rejected.
        golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
        swapped = list(golden["order"])
        swapped[0], swapped[1] = swapped[1], swapped[0]
        try:
            compare_transcript(
                golden,
                swapped,
                golden["events"],
                golden["responses"],
                golden["session_files"],
            )
            fail("selftest failed to reject out-of-order RPC transcript")
        except GateError as exc:
            if "order" not in str(exc):
                fail(f"selftest wrong order diagnostic: {exc}")
        missing_terminal = golden["events"][:-1]
        try:
            compare_transcript(
                golden,
                golden["order"],
                missing_terminal,
                golden["responses"],
                golden["session_files"],
            )
            fail("selftest failed to reject missing terminal RPC event")
        except GateError as exc:
            if "events" not in str(exc):
                fail(f"selftest wrong terminal-event diagnostic: {exc}")
        uncorrelated = copy.deepcopy(golden["responses"])
        for item in uncorrelated:
            if item.get("id"):
                item["id"] = "uncorrelated-id"
                break
        try:
            compare_transcript(
                golden,
                golden["order"],
                golden["events"],
                uncorrelated,
                golden["session_files"],
            )
            fail("selftest failed to reject uncorrelated RPC response id")
        except GateError as exc:
            if "response id" not in str(exc):
                fail(f"selftest wrong correlation diagnostic: {exc}")

        # Restore tampered evidence and prove a shortcut source exits the gate 2.
        shutil.copy2(GOLDEN, copy_root / "tests" / "rpc" / "golden" / "transcript.json")
        shutil.copy2(GOLDEN_MANIFEST, copy_root / "tests" / "rpc" / "golden" / "MANIFEST.sha256")
        shutil.copy2(
            ROOT / "oracle" / "corpus" / "fixtures" / "rpc" / "state.json",
            fixture,
        )
        shutil.copy2(ROOT / "tests" / "rpc" / "check_rpc_gate.py", copy_root / "tests" / "rpc" / "check_rpc_gate.py")
        events_path = copy_root / "src" / "rpc" / "events.blood"
        events_path.write_text(
            events_path.read_text(encoding="utf-8")
            + "\n// returns fixed events regardless of commands\n",
            encoding="utf-8",
        )
        shortcut_proc = subprocess.run(
            [sys.executable, str(copy_root / "tests" / "rpc" / "check_rpc_gate.py")],
            cwd=str(copy_root),
            capture_output=True,
            text=True,
        )
        if shortcut_proc.returncode != 2:
            fail(f"selftest shortcut gate expected exit 2, got {shortcut_proc.returncode}")
        if "forbidden shortcut" not in shortcut_proc.stderr:
            fail(f"selftest shortcut gate missing diagnostic: {shortcut_proc.stderr[:200]!r}")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
    print("rpc gate selftest OK")
    return 0


def main() -> int:
    try:
        if len(sys.argv) == 2 and sys.argv[1] == "--selftest":
            return selftest()
        if len(sys.argv) == 2 and sys.argv[1] == "--check-fixtures":
            check_fixtures(ROOT)
            print("rpc gate fixtures OK")
            return 0
        if len(sys.argv) != 1:
            fail("usage: check_rpc_gate.py [--selftest|--check-fixtures]")
        run_checks(ROOT)
        print("rpc gate OK")
        return 0
    except GateError as exc:
        print(f"rpc gate: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
