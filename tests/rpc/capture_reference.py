#!/usr/bin/env python3
"""Capture the reference RPC command/event transcript into tests/rpc/golden."""

from __future__ import annotations

import hashlib
import json
import os
import re
import select
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "oracle" / "corpus"))
import corpus_tool as corpus  # type: ignore

MANIFEST = corpus.load_manifest(ROOT / "oracle" / "manifest.json")
ORACLE_PI = Path(MANIFEST["oracle"]["pi_bin"])
GOLDEN_DIR = ROOT / "tests" / "rpc" / "golden"


class Normalizer:
    def __init__(self, sandbox: Path, manifest: dict):
        self.sandbox = str(sandbox)
        self.manifest = manifest
        self.ids: dict[str, str] = {}
        self.uuids: dict[str, str] = {}
        meta = manifest["oracle"]
        self.package_dir = meta.get("package_dir", "")
        self.package_root = meta.get("package_root", "")

    def map_id(self, value: str) -> str:
        if value not in self.ids:
            self.ids[value] = f"<ID_{len(self.ids)}>"
        return self.ids[value]

    def map_uuid(self, value: str) -> str:
        if value not in self.uuids:
            self.uuids[value] = f"<UUID_{len(self.uuids)}>"
        return self.uuids[value]

    def string(self, value: str) -> str:
        text = value.replace(self.sandbox, "<D>")
        if self.package_dir:
            text = text.replace(self.package_dir, "<PI_PACKAGE_DIR>")
        if self.package_root:
            text = text.replace(self.package_root, "<PI_PACKAGE_ROOT>")
        text = re.sub(r"127\.0\.0\.1:\d+", "127.0.0.1:<PORT>", text)
        text = re.sub(
            r"\d{4}-\d\d-\d\dT\d\d[-:]\d\d[-:]\d\d[.\-]\d+Z_[0-9a-f-]+\.jsonl",
            "<SESSION_FILE>",
            text,
        )
        text = re.sub(
            r"\b\d{4}-\d\d-\d\dT\d\d[-:]\d\d[-:]\d\d[.\-]\d+Z\b",
            "<TS>",
            text,
        )
        uuid_re = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
        text = uuid_re.sub(lambda m: self.map_uuid(m.group(0)), text)
        if re.fullmatch(r"[0-9a-f]{8}", text):
            text = self.map_id(text)
        return text

    def value(self, item):
        if isinstance(item, str):
            return self.string(item)
        if isinstance(item, list):
            return [self.value(v) for v in item]
        if isinstance(item, dict):
            out = {}
            for key, val in item.items():
                if key in ("timestamp", "timestampMs", "durationMs"):
                    out[key] = "<TIME>"
                else:
                    out[key] = self.value(val)
            return out
        return item


def build_commands(user_entry_id: str | None, original_session_file: str | None) -> list[dict]:
    commands = [
        {"id": "1", "type": "get_state"},
        {"id": "2", "type": "set_session_name", "name": "My Session"},
        {"id": "3", "type": "get_state"},
        {"id": "4", "type": "prompt", "message": "Say hello"},
        {"id": "5", "type": "get_state"},
        {"id": "6", "type": "get_messages"},
        {"id": "7", "type": "get_last_assistant_text"},
        {"id": "8", "type": "get_session_stats"},
        {"id": "9", "type": "get_entries"},
        {"id": "10", "type": "get_tree"},
        {"id": "11", "type": "get_fork_messages"},
        {"id": "12", "type": "bash", "command": "printf hi"},
        {"id": "13", "type": "get_messages"},
        {"id": "14", "type": "new_session"},
        {"id": "15", "type": "get_state"},
        {"id": "16", "type": "switch_session", "sessionPath": original_session_file or "__ORIGINAL__"},
        {"id": "17", "type": "get_state"},
        {"id": "18", "type": "fork", "entryId": user_entry_id or "__USER_ENTRY__"},
        {"id": "19", "type": "get_state"},
        {"id": "20", "type": "clone"},
        {"id": "21", "type": "get_state"},
        {"id": "22", "type": "steer", "message": "steer me"},
        {"id": "23", "type": "follow_up", "message": "follow me"},
        {"id": "24", "type": "get_state"},
        {"id": "25", "type": "clear_queue"},
        {"id": "26", "type": "abort"},
        {"id": "27", "type": "bogus"},
        {"id": "28", "type": "get_entries", "since": "nope"},
        {"id": "29", "type": "compact"},
    ]
    return commands


def run_reference(pi_bin: str, model_host: str = "reference") -> tuple[list[dict], list[dict], list[str], list[dict], dict]:
    sandbox = Path(tempfile.mkdtemp(prefix="rpc-capture-"))
    mock = corpus.MockProvider("text", False)
    try:
        for sub in ("agent", "cwd", "sessions", "home", "tmp"):
            (sandbox / sub).mkdir(parents=True, exist_ok=True)
        (sandbox / "agent" / "models.json").write_text(
            json.dumps(corpus.MODELS_CONFIG(mock.port), indent=2) + "\n", encoding="utf-8"
        )
        env = corpus.base_env(sandbox)
        base = [
            pi_bin,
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
            "--no-extensions",
            "--no-skills",
            "--no-prompt-templates",
            "--no-themes",
            "--no-context-files",
        ]
        proc = subprocess.Popen(
            base,
            cwd=str(sandbox / "cwd"),
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        buf = b""
        records: list[dict] = []

        def read_available(wait: float = 0.2) -> None:
            nonlocal buf
            deadline = time.time() + wait
            while True:
                remaining = deadline - time.time()
                ready, _, _ = select.select([proc.stdout], [], [], max(remaining, 0.0))
                if not ready:
                    break
                chunk = os.read(proc.stdout.fileno(), 65536)
                if not chunk:
                    break
                buf += chunk
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    if line.strip():
                        records.append(json.loads(line))

        def send(command: dict, wait_settled: bool = False) -> None:
            assert proc.stdin is not None
            proc.stdin.write((json.dumps(command, separators=(",", ":")) + "\n").encode())
            proc.stdin.flush()
            deadline = time.time() + 15
            while time.time() < deadline:
                read_available(0.1)
                if any(r.get("type") == "response" and r.get("id") == command["id"] for r in records):
                    if not wait_settled or any(r.get("type") == "agent_settled" for r in records):
                        return
                if proc.poll() is not None:
                    return
            raise RuntimeError(f"timeout waiting for RPC response {command['id']}")

        phases = build_commands(None, None)
        for command in phases:
            if command["id"] == "14":
                # Resolve dynamic identifiers from earlier responses before continuing.
                response9 = next(r for r in records if r.get("id") == "9")
                response1 = next(r for r in records if r.get("id") == "1")
                user_entry = None
                for entry in response9["data"]["entries"]:
                    message = entry.get("message")
                    if entry.get("type") == "message" and isinstance(message, dict) and message.get("role") == "user":
                        user_entry = entry.get("id")
                        break
                original_session = response1["data"].get("sessionFile")
                remaining = build_commands(user_entry, original_session)
                for later in remaining[13:]:
                    send(later, wait_settled=later["id"] == "4")
                break
            send(command, wait_settled=command["id"] == "4")
        assert proc.stdin is not None
        proc.stdin.close()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        read_available(0.1)
        stderr = proc.stderr.read().decode("utf-8") if proc.stderr else ""
        if stderr:
            raise RuntimeError(f"reference RPC stderr: {stderr[:500]}")
        normalizer = Normalizer(sandbox, MANIFEST)
        responses = [r for r in records if r.get("type") == "response"]
        events = [r for r in records if r.get("type") != "response"]
        normalized_responses = [normalizer.value(r) for r in responses]
        normalized_events = [normalizer.value(r) for r in events]
        order = [
            ("response:" + str(r.get("id")) if r.get("type") == "response" else "event:" + str(r.get("type")))
            for r in records
        ]
        session_snapshots: list[dict] = []
        files = sorted((sandbox / "sessions").glob("*.jsonl"))
        for index, path in enumerate(files):
            file_normalizer = Normalizer(sandbox, MANIFEST)
            entries = []
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    entries.append(file_normalizer.value(json.loads(line)))
            session_snapshots.append({"index": index, "entries": entries})
        return responses, events, order, session_snapshots, {"normalized_responses": normalized_responses, "normalized_events": normalized_events}
    finally:
        mock.stop()
        shutil.rmtree(sandbox, ignore_errors=True)


def capture() -> None:
    responses, events, order, session_snapshots, normalized = run_reference(str(ORACLE_PI))
    golden = {
        "schema": 1,
        "provenance": {
            "corpus_id": MANIFEST["corpus_id"],
            "oracle_pi_bin": str(ORACLE_PI),
            "oracle_pi_sha256": hashlib.sha256(ORACLE_PI.read_bytes()).hexdigest(),
            "generation": "python3 tests/rpc/capture_reference.py",
            "normalization": "sandbox/port/session/uuid/timestamp/id placeholders; LF JSON records",
        },
        "commands": build_commands("<USER_ENTRY_ID>", "<ORIGINAL_SESSION_FILE>"),
        "responses": normalized["normalized_responses"],
        "events": normalized["normalized_events"],
        "order": order,
        "session_files": session_snapshots,
    }
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    (GOLDEN_DIR / "transcript.json").write_text(json.dumps(golden, indent=2) + "\n", encoding="utf-8")
    lines = [
        f"{hashlib.sha256((GOLDEN_DIR / 'transcript.json').read_bytes()).hexdigest()}  transcript.json"
    ]
    (GOLDEN_DIR / "MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("captured RPC transcript:", len(responses), "responses,", len(events), "events,", len(session_snapshots), "session files")


if __name__ == "__main__":
    capture()
