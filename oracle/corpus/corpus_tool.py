#!/usr/bin/env python3
"""Record, verify and replay the deterministic reference-pi golden corpus."""

from __future__ import annotations

import argparse
import copy
import hashlib
import http.server
import json
import os
import pty
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import fcntl
import termios
import struct
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CORPUS_DIR = Path(__file__).resolve().parent
FIXTURES_DIR = CORPUS_DIR / "fixtures"
DEFAULT_INDEX = CORPUS_DIR / "index.json"
DEFAULT_MANIFEST = ROOT / "oracle" / "manifest.json"

GENERATOR_VERSION = "bloodpi-corpus-tool-1"
CORPUS_REVISION = "bloodpi-corpus-1"

NORMALIZATION_RULES = {
    "sandbox_path": "replace the temporary corpus sandbox absolute path and its session slug with <SANDBOX>",
    "package_root": "replace the frozen pi store/package/node paths with <PI_STORE>, <PI_PACKAGE_DIR>, <PI_PACKAGE_ROOT>, <NODE_BIN>",
    "loopback_port": "replace the ephemeral loopback mock-server port with <PORT>",
    "timestamps": "replace ISO timestamps and Unix-millisecond message timestamps with <TIMESTAMP>/<TIMESTAMP_MS>",
    "session_ids": "replace UUIDs and 8-hex session entry ids with sequential <UUID_n>/<ENTRY_ID_n> placeholders",
    "durations": "replace durationMs, wall_time_seconds and codemode wall time with <DURATION_MS>/<WALL_TIME_SECONDS>/<WALL_TIME>",
    "cursor_blink": "replace terminal cursor show/hide escape sequences with <CURSOR> in TUI frames",
    "authorization_header": "redact the mock provider Authorization header value to <REDACTED>",
}

REQUIRED_CATEGORIES = (
    "cli",
    "headless",
    "rpc",
    "session",
    "tools",
    "providers",
    "tui",
    "extensions",
    "packages",
    "mcp",
    "codemode",
    "negative",
)

UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
TIMESTAMP_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z")
FILENAME_TIMESTAMP_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}-\d{3}Z")
TIMESTAMP_MS_RE = re.compile(r'("timestamp"):\d{13}')
DURATION_MS_RE = re.compile(r'("durationMs"):\d+(?:\.\d+)?')
WALL_TIME_RE = re.compile(r'("wall_time_seconds"):\d+(?:\.\d+)?')
WALL_TEXT_RE = re.compile(r"Wall time \d+(?:\.\d+)? seconds")
ENTRY_ID_RE = re.compile(
    r'"((?:parentId|id|firstKeptEntryId|fromId|targetId|leafId))":"([0-9a-f]{8})"'
)
URL_RE = re.compile(r"https?://([^/\s\"'<>]+)", re.IGNORECASE)
HOST_TEMP_RE = re.compile(r"(?:/tmp/|/home/|/var/folders/|/private/tmp/|/nix/store/)")
TIME_OF_DAY_RE = re.compile(r"(?<!\d)\d{2}:\d{2}:\d{2}(?!\d)")

MODELS_CONFIG = lambda port: {
    "providers": {
        "mock": {
            "baseUrl": f"http://127.0.0.1:{port}/v1",
            "apiKey": "test-key",
            "api": "openai-completions",
            "authHeader": True,
            "models": [
                {
                    "id": "mock-chat",
                    "name": "Mock Chat",
                    "input": ["text"],
                    "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
                    "contextWindow": 128000,
                    "maxTokens": 1024,
                }
            ],
        }
    }
}


def fail(message: str, code: int = 2) -> None:
    print(f"corpus error: {message}", file=sys.stderr)
    raise SystemExit(code)


def canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def sha256_obj(obj: Any) -> str:
    return sha256_text(canonical(obj))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json_atomic(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def load_manifest(path: Path) -> dict:
    if not path.is_file():
        fail(f"missing oracle manifest: {path}")
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"invalid oracle manifest {path}: {exc}")
    oracle = manifest.get("oracle", {})
    for key in ("pi_bin", "package_root", "package_dir", "store_path", "node_bin", "version"):
        if not oracle.get(key):
            fail(f"oracle manifest missing oracle.{key}")
    pi_bin = Path(oracle["pi_bin"])
    if not pi_bin.is_file():
        fail(f"missing frozen oracle binary: {pi_bin}")
    return manifest


def oracle_metadata(manifest: dict) -> dict:
    oracle = manifest["oracle"]
    return {
        "version": oracle["version"],
        "version_output": oracle.get("version_output", oracle["version"]),
        "binary_sha256": oracle["hashes"]["pi_bin_sha256"],
        "node_version": oracle.get("node_version", ""),
        "package_json_sha256": oracle["hashes"].get("package_json_sha256", ""),
        "store_path": oracle["store_path"],
        "package_root": oracle["package_root"],
        "package_dir": oracle["package_dir"],
        "node_bin": oracle["node_bin"],
        "pi_bin": oracle["pi_bin"],
    }


def make_ctx(sandbox: Path, port: int | None, manifest: dict) -> dict:
    meta = oracle_metadata(manifest)
    replacements: dict[str, str] = {}
    sandbox_str = str(sandbox)
    slug = sandbox_str.lstrip("/").replace("/", "-").replace(":", "-")
    replacements[sandbox_str] = "<SANDBOX>"
    replacements[sandbox_str.lstrip("/")] = "<SANDBOX>"
    replacements[slug] = "<SANDBOX>"
    for key, token in (
        ("package_dir", "<PI_PACKAGE_DIR>"),
        ("package_root", "<PI_PACKAGE_ROOT>"),
        ("store_path", "<PI_STORE>"),
        ("node_bin", "<NODE_BIN>"),
    ):
        value = meta.get(key)
        if value:
            replacements[value] = token
    if port:
        replacements[f"127.0.0.1:{port}"] = "127.0.0.1:<PORT>"
        replacements[f"localhost:{port}"] = "localhost:<PORT>"
    return {"replacements": replacements, "port": port}


def apply_replacements(text: str, ctx: dict) -> str:
    for old in sorted(ctx["replacements"], key=len, reverse=True):
        text = text.replace(old, ctx["replacements"][old])
    return text


def normalize_text(text: str, ctx: dict, cursor: bool = False) -> str:
    s = apply_replacements(text, ctx)
    if cursor:
        s = re.sub(r"\x1b\[\?25[hl]", "<CURSOR>", s)
    s = TIMESTAMP_RE.sub("<TIMESTAMP>", s)
    s = FILENAME_TIMESTAMP_RE.sub("<TIMESTAMP>", s)
    s = TIMESTAMP_MS_RE.sub(r'\1:"<TIMESTAMP_MS>"', s)
    s = DURATION_MS_RE.sub(r'\1:"<DURATION_MS>"', s)
    s = WALL_TIME_RE.sub(r'\1:"<WALL_TIME_SECONDS>"', s)
    s = WALL_TEXT_RE.sub("Wall time <WALL_TIME> seconds", s)

    uuid_map: dict[str, str] = {}

    def repl_uuid(match: re.Match) -> str:
        value = match.group(0)
        if value not in uuid_map:
            uuid_map[value] = f"<UUID_{len(uuid_map) + 1}>"
        return uuid_map[value]

    s = UUID_RE.sub(repl_uuid, s)

    id_map: dict[str, str] = {}

    def repl_entry_id(match: re.Match) -> str:
        key, value = match.group(1), match.group(2)
        if value not in id_map:
            id_map[value] = f"<ENTRY_ID_{len(id_map) + 1}>"
        return f'"{key}":"{id_map[value]}"'

    s = ENTRY_ID_RE.sub(repl_entry_id, s)
    return s


def normalize_value(value: Any, ctx: dict) -> Any:
    if isinstance(value, str):
        return normalize_text(value, ctx)
    if isinstance(value, list):
        return [normalize_value(item, ctx) for item in value]
    if isinstance(value, dict):
        return {key: normalize_value(item, ctx) for key, item in value.items()}
    return value


def normalize_wire(requests: list[dict], ctx: dict) -> list[dict]:
    wire = []
    for request in requests:
        headers = {}
        for name in ("content-type", "accept", "authorization", "host"):
            value = request["headers"].get(name)
            if name == "authorization":
                headers[name] = "<REDACTED>"
            elif value is not None:
                headers[name] = normalize_text(value, ctx)
        body = json.loads(request["raw_body"].decode("utf-8") or "{}")
        wire.append(
            {
                "method": request["method"],
                "path": normalize_text(request["path"], ctx),
                "headers": headers,
                "body": normalize_value(body, ctx),
            }
        )
    return wire


class MockProvider:
    def __init__(self, mode: str, capture_wire: bool):
        self.mode = mode
        self.capture_wire = capture_wire
        self.requests: list[dict] = []
        self._server = http.server.HTTPServer(("127.0.0.1", 0), self._make_handler())
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def _make_handler(self):
        provider = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_POST(self):
                length = int(self.headers.get("content-length", "0"))
                raw_body = self.rfile.read(length)
                provider.requests.append(
                    {
                        "method": "POST",
                        "path": self.path,
                        "headers": {k.lower(): v for k, v in self.headers.items()},
                        "raw_body": raw_body,
                    }
                )
                try:
                    body = json.loads(raw_body.decode("utf-8") or "{}")
                except json.JSONDecodeError:
                    body = {}
                messages = body.get("messages", [])
                chunks = provider._chunks(messages)
                payload = bytearray()
                for chunk in chunks:
                    payload += b"data: " + json.dumps(chunk, separators=(",", ":")).encode() + b"\n\n"
                payload += b"data: [DONE]\n\n"
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                self.wfile.flush()

            def log_message(self, *args):
                return

        return Handler

    def _chunks(self, messages: list[dict]) -> list[dict]:
        base = {
            "id": "chatcmpl-mock",
            "object": "chat.completion.chunk",
            "created": 0,
            "model": "mock-chat",
        }
        tool_messages = [m for m in messages if isinstance(m, dict) and m.get("role") == "tool"]
        calls: list[dict] = []
        if self.mode == "tools":
            if not tool_messages:
                calls = [
                    {
                        "id": "call_1",
                        "type": "function",
                        "function": {"name": "read", "arguments": '{"path":"input.txt"}'},
                    }
                ]
            elif len(tool_messages) == 1:
                calls = [
                    {
                        "id": "call_2",
                        "type": "function",
                        "function": {
                            "name": "bash",
                            "arguments": '{"command":"printf \\"from-bash\\\\n\\""}',
                        },
                    }
                ]
        elif tool_messages:
            return [
                {
                    **base,
                    "choices": [
                        {
                            "index": 0,
                            "delta": {"role": "assistant", "content": self._final_text()},
                            "finish_reason": None,
                        }
                    ],
                },
                {
                    **base,
                    "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 12, "completion_tokens": 2, "total_tokens": 14},
                },
            ]
        elif self.mode == "extension":
            calls = [
                {
                    "id": "call_ext_1",
                    "type": "function",
                    "function": {"name": "hello", "arguments": "{}"},
                }
            ]
        elif self.mode == "codemode":
            calls = [
                {
                    "id": "call_cm_1",
                    "type": "function",
                    "function": {
                        "name": "codemode",
                        "arguments": json.dumps({"code": "return 1 + 2;"}),
                    },
                }
            ]
        if calls:
            tool_calls = [
                {
                    "index": i,
                    "id": call["id"],
                    "type": "function",
                    "function": call["function"],
                }
                for i, call in enumerate(calls)
            ]
            return [
                {
                    **base,
                    "choices": [
                        {
                            "index": 0,
                            "delta": {"role": "assistant", "tool_calls": tool_calls},
                            "finish_reason": None,
                        }
                    ],
                },
                {
                    **base,
                    "choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls"}],
                },
            ]
        return [
            {
                **base,
                "choices": [
                    {
                        "index": 0,
                        "delta": {"role": "assistant", "content": self._final_text()},
                        "finish_reason": None,
                    }
                ],
            },
            {
                **base,
                "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 12, "completion_tokens": 1, "total_tokens": 13},
            },
        ]

    def _final_text(self) -> str:
        if self.mode == "codemode":
            return "Codemode done"
        return "Hello"

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()


EXTENSION_SOURCE = '''import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

export default function (pi: ExtensionAPI) {
  pi.registerTool({
    name: "hello",
    label: "Hello",
    description: "Return a fixed extension greeting",
    parameters: { type: "object", properties: {}, required: [] } as any,
    async execute() {
      return { content: [{ type: "text", text: "hello-from-extension" }], details: {} };
    },
  });
}
'''

PACKAGE_JSON = json.dumps(
    {"name": "corpus-local-pkg", "version": "0.0.1", "pi": {"extensions": ["ext.ts"]}}, indent=2
) + "\n"
PACKAGE_EXT = """export default function (pi) {
  pi.registerCommand("corpus-hi", { description: "Corpus fixture command", handler: async () => {} });
}
"""

BASE_ARGS = [
    "{PI}",
    "--provider",
    "mock",
    "--model",
    "mock-chat",
    "--api-key",
    "test-key",
]
QUIET_FLAGS = [
    "--no-extensions",
    "--no-skills",
    "--no-prompt-templates",
    "--no-themes",
    "--no-context-files",
]
BUILTIN_ARGS = [
    "--no-skills",
    "--no-prompt-templates",
    "--no-themes",
    "--no-context-files",
]

SCENARIOS: list[dict] = [
    {
        "id": "cli/version",
        "category": "cli",
        "title": "CLI --version output",
        "description": "Frozen reference version string on stdout with exit 0.",
        "input": {"argv": ["{PI}", "--version"], "capture_files": None, "mock": None, "pty": None},
        "expect_exit": 0,
        "invariants": ["cli --version prints the frozen reference version to stdout and exits 0"],
    },
    {
        "id": "cli/help",
        "category": "cli",
        "title": "CLI --help output",
        "description": "Frozen reference help output captured in a deterministic isolated environment.",
        "input": {"argv": ["{PI}", "--help"], "capture_files": None, "mock": None, "pty": None},
        "expect_exit": 0,
        "invariants": ["cli --help prints the complete reference option surface to stdout and exits 0"],
    },
    {
        "id": "headless/text",
        "category": "headless",
        "title": "Headless print mode against a loopback mock provider",
        "description": "pi -p prints final assistant text from a recorded local OpenAI-completions mock response.",
        "input": {
            "argv": BASE_ARGS + QUIET_FLAGS + ["-p", "Say hello"],
            "mock": {"mode": "text"},
            "capture_files": None,
            "pty": None,
            "capture_wire": False,
        },
        "expect_exit": 0,
        "invariants": ["headless print mode returns only the final assistant text and exits 0"],
    },
    {
        "id": "headless/json",
        "category": "headless",
        "title": "Headless JSON event stream against a loopback mock provider",
        "description": "pi --mode json emits the normalized reference JSONL event stream.",
        "input": {
            "argv": BASE_ARGS + ["--mode", "json"] + QUIET_FLAGS + ["-p", "Say hello"],
            "mock": {"mode": "text"},
            "capture_files": None,
            "pty": None,
            "capture_wire": False,
        },
        "expect_exit": 0,
        "invariants": ["headless JSONL stream starts with session header and ends with agent_end and exit 0"],
    },
    {
        "id": "rpc/state",
        "category": "rpc",
        "title": "RPC get_state and get_commands responses",
        "description": "Persistent RPC mode answers correlated JSONL commands and exits cleanly on stdin EOF.",
        "input": {
            "argv": BASE_ARGS
            + ["--mode", "rpc", "--no-session"]
            + QUIET_FLAGS,
            "stdin": '{"id":"req-1","type":"get_state"}\n{"id":"req-2","type":"get_commands"}\n',
            "mock": {"mode": "text"},
            "capture_files": None,
            "pty": None,
            "capture_wire": False,
        },
        "expect_exit": 0,
        "invariants": ["RPC responses correlate request ids and put protocol records only on stdout"],
    },
    {
        "id": "session/basic",
        "category": "session",
        "title": "Session JSONL created by a headless run",
        "description": "A completed headless run persists normalized reference session JSONL with session header and messages.",
        "input": {
            "argv": BASE_ARGS
            + ["--mode", "json", "--session-dir", "{SANDBOX}/sessions"]
            + QUIET_FLAGS
            + ["-p", "Say hello"],
            "mock": {"mode": "text"},
            "capture_files": ["sessions"],
            "pty": None,
            "capture_wire": False,
        },
        "expect_exit": 0,
        "invariants": ["session file is valid JSONL with version 3 header, message entries and parent linkage"],
    },
    {
        "id": "tools/flow",
        "category": "tools",
        "title": "Built-in read and bash tool execution flow",
        "description": "Mock provider requests read and bash tool calls; reference executes both and records tool lifecycle events.",
        "input": {
            "argv": BASE_ARGS + ["--mode", "json", "--no-session"] + QUIET_FLAGS + ["-p", "Do tools"],
            "mock": {"mode": "tools"},
            "files": {"cwd/input.txt": "file-content\n"},
            "capture_files": None,
            "pty": None,
            "capture_wire": False,
        },
        "expect_exit": 0,
        "invariants": ["read and bash tool calls emit start/end lifecycle with matching results and no dangling calls"],
    },
    {
        "id": "providers/openai-completions",
        "category": "providers",
        "title": "OpenAI Chat Completions wire request normalization",
        "description": "Loopback mock provider captures the complete normalized reference request body, path, headers and redacted auth.",
        "input": {
            "argv": BASE_ARGS + QUIET_FLAGS + ["-p", "Say hello"],
            "mock": {"mode": "text"},
            "capture_files": None,
            "pty": None,
            "capture_wire": True,
        },
        "expect_exit": 0,
        "invariants": ["provider wire request targets /v1/chat/completions with redacted authorization and recorded body"],
    },
    {
        "id": "tui/startup",
        "category": "tui",
        "title": "TUI startup frame at fixed 80x24 terminal size",
        "description": "PTY captures the normalized startup frame and sends scripted Ctrl+C keys to exit.",
        "input": {
            "argv": BASE_ARGS + ["--no-session"] + QUIET_FLAGS,
            "mock": {"mode": "text"},
            "capture_files": None,
            "pty": {"cols": 80, "rows": 24, "keys": ["Ctrl+C", "Ctrl+C"]},
            "capture_wire": False,
        },
        "expect_exit": 0,
        "invariants": ["TUI startup renders the reference frame and restores the terminal on scripted Ctrl+C exit"],
    },
    {
        "id": "extensions/tool",
        "category": "extensions",
        "title": "Unmodified TypeScript extension tool loaded from agent extensions",
        "description": "Extension registers a tool; mock provider invokes it and reference emits extension tool lifecycle events.",
        "input": {
            "argv": BASE_ARGS + ["--mode", "json", "--no-session"] + BUILTIN_ARGS + ["-p", "Use extension"],
            "mock": {"mode": "extension"},
            "files": {"agent/extensions/hello.ts": EXTENSION_SOURCE},
            "capture_files": None,
            "pty": None,
            "capture_wire": False,
        },
        "expect_exit": 0,
        "invariants": ["extension tool executes unmodified from the agent extensions directory and returns its text result"],
    },
    {
        "id": "packages/local-install",
        "category": "packages",
        "title": "Local package install writes project package declaration",
        "description": "pi install --local registers a local package in .pi/settings.json without network access.",
        "input": {
            "argv": ["{PI}", "install", "{PKG_DIR}", "--local"],
            "mock": None,
            "files": {"pkg/package.json": PACKAGE_JSON, "pkg/ext.ts": PACKAGE_EXT},
            "capture_files": ["cwd/.pi/settings.json"],
            "pty": None,
            "capture_wire": False,
        },
        "expect_exit": 0,
        "invariants": ["local package install reports installing and installed paths and writes a relative package entry"],
    },
    {
        "id": "mcp/list-empty",
        "category": "mcp",
        "title": "MCP list with no configured servers",
        "description": "pi mcp list --json reports empty servers and errors lists.",
        "input": {"argv": ["{PI}", "mcp", "list", "--json"], "mock": None, "capture_files": None, "pty": None},
        "expect_exit": 0,
        "invariants": ["mcp list --json emits valid JSON with empty servers and errors arrays"],
    },
    {
        "id": "codemode/basic",
        "category": "codemode",
        "title": "Built-in codemode tool executing a QuickJS script",
        "description": "Mock provider requests codemode; reference loads builtin extension and returns script output.",
        "input": {
            "argv": BASE_ARGS
            + ["--tools", "+codemode", "--mode", "json", "--no-session"]
            + BUILTIN_ARGS
            + ["-p", "Run code"],
            "mock": {"mode": "codemode"},
            "capture_files": None,
            "pty": None,
            "capture_wire": False,
        },
        "expect_exit": 0,
        "invariants": ["codemode executes JavaScript in the reference QuickJS sandbox and reports Script completed output 3"],
    },
    {
        "id": "negative/unknown-flag",
        "category": "negative",
        "title": "CLI rejects an unknown flag",
        "description": "Reference usage error for an unknown option before any session is created.",
        "input": {"argv": ["{PI}", "--definitely-not-a-flag"], "mock": {"mode": "text"}, "capture_files": None, "pty": None},
        "expect_exit": 1,
        "error_class": "usage",
        "invariants": ["unknown option exits nonzero with Error: Unknown option naming the flag and creates no session"],
    },
    {
        "id": "negative/session-id-conflict",
        "category": "negative",
        "title": "CLI rejects conflicting session-id and continue selectors",
        "description": "Reference selector conflict error before any session is created.",
        "input": {
            "argv": ["{PI}", "--session-id", "abc", "--continue"],
            "mock": {"mode": "text"},
            "capture_files": None,
            "pty": None,
        },
        "expect_exit": 1,
        "error_class": "usage",
        "invariants": ["conflicting session selectors exit nonzero with Error: --session-id cannot be combined"],
    },
    {
        "id": "negative/unknown-provider",
        "category": "negative",
        "title": "CLI rejects an unknown provider",
        "description": "Reference provider selection error without any network call.",
        "input": {
            "argv": [
                "{PI}",
                "--provider",
                "nonexistent",
                "--model",
                "nonexistent",
                "--api-key",
                "test-key",
                "--no-session",
                "--no-extensions",
                "--no-skills",
                "--no-prompt-templates",
                "--no-themes",
                "--no-context-files",
                "-p",
                "hi",
            ],
            "mock": {"mode": "text"},
            "capture_files": None,
            "pty": None,
        },
        "expect_exit": 1,
        "error_class": "provider_config",
        "invariants": ["unknown provider exits nonzero with Error: Unknown provider and no session file"],
    },
]

SCENARIO_BY_ID = {spec["id"]: spec for spec in SCENARIOS}


def materialize_files(sandbox: Path, files: dict[str, str]) -> None:
    for rel, content in files.items():
        target = sandbox / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")


def base_env(sandbox: Path, pty_mode: bool = False) -> dict[str, str]:
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(sandbox / "home"),
        "TMPDIR": str(sandbox / "tmp"),
        "XDG_CONFIG_HOME": str(sandbox / "cfg"),
        "XDG_CACHE_HOME": str(sandbox / "cache"),
        "XDG_DATA_HOME": str(sandbox / "data"),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "TERM": "xterm-256color" if pty_mode else "dumb",
        "NO_COLOR": "1",
        "CI": "1",
        "PI_CODING_AGENT_DIR": str(sandbox / "agent"),
    }
    for key in ("HOME", "TMPDIR", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "PI_CODING_AGENT_DIR"):
        Path(env[key]).mkdir(parents=True, exist_ok=True)
    return env


def substitute_arg(arg: str, sandbox: Path, pi_bin: str) -> str:
    return (
        arg.replace("{PI}", pi_bin)
        .replace("{SANDBOX}", str(sandbox))
        .replace("{PKG_DIR}", str(sandbox / "pkg"))
    )


def run_tui(cmd: list[str], env: dict[str, str], cwd: Path, pty_cfg: dict) -> dict:
    cols, rows = int(pty_cfg.get("cols", 80)), int(pty_cfg.get("rows", 24))
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        env=env,
        stdin=slave,
        stdout=slave,
        stderr=slave,
        close_fds=True,
    )
    os.close(slave)
    frame = bytearray()
    deadline = time.time() + 6.0
    idle_since: float | None = None
    try:
        while time.time() < deadline:
            ready, _, _ = select.select([master], [], [], 0.05)
            if ready:
                try:
                    chunk = os.read(master, 65536)
                except OSError:
                    break
                if not chunk:
                    break
                frame += chunk
                if b"escape interrupt" in frame:
                    idle_since = time.time()
            elif idle_since is not None and time.time() - idle_since > 0.35:
                break
        keys = pty_cfg.get("keys", ["Ctrl+C"])
        for key in keys:
            payload = b"\x03" if key == "Ctrl+C" else key.encode()
            try:
                os.write(master, payload)
            except OSError:
                pass
            time.sleep(0.1)
        try:
            proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    finally:
        try:
            os.close(master)
        except OSError:
            pass
    return {"exit_code": proc.returncode, "frame": bytes(frame).decode("utf-8", errors="replace"), "stdout": "", "stderr": ""}


def run_once(spec: dict, logical_input: dict, manifest: dict) -> tuple[dict, Path, dict]:
    sandbox = Path(tempfile.mkdtemp(prefix="pi-corpus-"))
    meta = oracle_metadata(manifest)
    mock = None
    try:
        materialize_files(sandbox, logical_input.get("files", {}))
        port = None
        if logical_input.get("mock"):
            mock = MockProvider(logical_input["mock"]["mode"], bool(logical_input.get("capture_wire")))
            port = mock.port
            agent = sandbox / "agent"
            agent.mkdir(parents=True, exist_ok=True)
            (agent / "models.json").write_text(
                json.dumps(MODELS_CONFIG(port), indent=2) + "\n", encoding="utf-8"
            )
        pty_cfg = logical_input.get("pty")
        env = base_env(sandbox, pty_mode=bool(pty_cfg))
        cmd = [substitute_arg(arg, sandbox, meta["pi_bin"]) for arg in logical_input["argv"]]
        cwd = sandbox / "cwd"
        cwd.mkdir(parents=True, exist_ok=True)
        if pty_cfg:
            raw = run_tui(cmd, env, cwd, pty_cfg)
        else:
            # File-backed capture avoids Node pipe-buffer truncation races when the
            # reference writes a large buffered stdout block and exits immediately.
            out_path = sandbox / ".stdout"
            err_path = sandbox / ".stderr"
            stdin_text = logical_input.get("stdin")
            run_kwargs: dict[str, Any] = {
                "cwd": str(cwd),
                "env": env,
                "timeout": float(logical_input.get("timeout_seconds", 60)),
            }
            if stdin_text is not None:
                run_kwargs["input"] = stdin_text.encode("utf-8")
            else:
                run_kwargs["stdin"] = subprocess.DEVNULL
            try:
                with out_path.open("wb") as out_f, err_path.open("wb") as err_f:
                    run_kwargs["stdout"] = out_f
                    run_kwargs["stderr"] = err_f
                    proc = subprocess.run(cmd, **run_kwargs)
                raw = {
                    "exit_code": proc.returncode,
                    "stdout": out_path.read_text(encoding="utf-8", errors="replace"),
                    "stderr": err_path.read_text(encoding="utf-8", errors="replace"),
                }
            except subprocess.TimeoutExpired:
                fail(f"scenario {spec['id']} timed out")
        ctx = make_ctx(sandbox, port, manifest)
        expected: dict[str, Any] = {"exit_code": raw["exit_code"]}
        if pty_cfg:
            expected["frame"] = normalize_text(raw["frame"], ctx, cursor=True)
            expected["stdout"] = ""
            expected["stderr"] = ""
        else:
            expected["stdout"] = normalize_text(raw["stdout"], ctx)
            expected["stderr"] = normalize_text(raw["stderr"], ctx)
        if logical_input.get("capture_files"):
            files: dict[str, str] = {}
            for rel in logical_input["capture_files"]:
                root = sandbox / rel
                candidates = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
                for path in candidates:
                    rel_path = path.relative_to(sandbox).as_posix()
                    norm_key = normalize_text(rel_path, ctx)
                    files[norm_key] = normalize_text(path.read_text(encoding="utf-8", errors="replace"), ctx)
            expected["files"] = files
        if logical_input.get("capture_wire") and mock is not None:
            expected["wire"] = normalize_wire(mock.requests, ctx)
        expected["invariants"] = spec["invariants"]
        if spec.get("error_class"):
            expected["error_class"] = spec["error_class"]
        return expected, sandbox, ctx
    finally:
        if mock is not None:
            mock.stop()
        shutil.rmtree(sandbox, ignore_errors=True)


def first_diff(a: Any, b: Any, path: str = "expected") -> str:
    if type(a) is not type(b):
        return f"{path}: type {type(a).__name__} != {type(b).__name__}"
    if isinstance(a, dict):
        keys = sorted(set(a) | set(b))
        for key in keys:
            if key not in a:
                return f"{path}.{key}: missing on first"
            if key not in b:
                return f"{path}.{key}: missing on second"
            diff = first_diff(a[key], b[key], f"{path}.{key}")
            if diff:
                return diff
        return ""
    if isinstance(a, list):
        if len(a) != len(b):
            return f"{path}: length {len(a)} != {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            diff = first_diff(x, y, f"{path}[{i}]")
            if diff:
                return diff
        return ""
    if a != b:
        if isinstance(a, str) and isinstance(b, str):
            limit = min(len(a), len(b))
            index = next((i for i in range(limit) if a[i] != b[i]), limit)
            return (
                f"{path}: first difference at char {index}: "
                f"{a[max(0, index - 80):index + 120]!r} != {b[max(0, index - 80):index + 120]!r}"
            )
        return f"{path}: {a!r} != {b!r}"
    return ""


def verify_manifest_oracle(manifest: dict) -> dict:
    meta = oracle_metadata(manifest)
    actual = sha256_file(Path(meta["pi_bin"]))
    if actual != meta["binary_sha256"]:
        fail(
            f"oracle binary hash drift for frozen pi at {meta['pi_bin']}: "
            f"manifest {meta['binary_sha256']}, actual {actual}"
        )
    return meta


def fixture_provenance(fixture: dict) -> dict:
    return {
        "id": fixture["id"],
        "category": fixture["category"],
        "input": fixture["input"],
        "expected": fixture["expected"],
        "normalization": fixture["normalization"],
        "oracle": fixture["oracle"],
        "manifest_revision": fixture.get("manifest_revision"),
    }


def compute_hashes(fixture: dict) -> dict:
    return {
        "input_sha256": sha256_obj(fixture["input"]),
        "expected_sha256": sha256_obj(fixture["expected"]),
        "provenance_sha256": sha256_obj(fixture_provenance(fixture)),
    }


def fixture_rel_path(fixture_id: str) -> str:
    category, name = fixture_id.split("/", 1)
    return f"fixtures/{category}/{name}.json"


def build_fixture(spec: dict, logical_input: dict, expected: dict, manifest: dict) -> dict:
    meta = oracle_metadata(manifest)
    fixture: dict[str, Any] = {
        "schema": 1,
        "id": spec["id"],
        "category": spec["category"],
        "title": spec["title"],
        "description": spec["description"],
        "input": logical_input,
        "expected": expected,
        "manifest_revision": CORPUS_REVISION,
        "normalization": sorted(NORMALIZATION_RULES.keys()),
        "oracle": {
            "generator_version": GENERATOR_VERSION,
            "version": meta["version"],
            "version_output": meta["version_output"],
            "binary_sha256": meta["binary_sha256"],
            "node_version": meta["node_version"],
            "package_json_sha256": meta["package_json_sha256"],
            "runs": 2,
            "identical_runs": True,
            "command": logical_input["argv"],
        },
    }
    fixture["hashes"] = compute_hashes(fixture)
    return fixture


def run_scenario_twice_check(spec: dict, manifest: dict) -> dict:
    logical_input = copy.deepcopy(spec["input"])
    results = []
    for _ in range(2):
        formatted, _, _ = run_once(spec, logical_input, manifest)
        if spec.get("expect_exit") is not None and formatted["exit_code"] != spec["expect_exit"]:
            fail(
                f"reference run for {spec['id']} exited {formatted['exit_code']}, "
                f"expected {spec['expect_exit']}; stderr={formatted['stderr'][:300]!r}"
            )
        results.append(formatted)
    diff = first_diff(results[0], results[1])
    if diff:
        fail(f"non-deterministic reference output for {spec['id']}: {diff}")
    return results[0]


def cmd_record(args) -> int:
    manifest_path = Path(args.manifest).resolve() if args.manifest else DEFAULT_MANIFEST
    manifest = load_manifest(manifest_path)
    verify_manifest_oracle(manifest)
    corpus_dir = Path(args.corpus_dir).resolve() if args.corpus_dir else CORPUS_DIR
    fixtures_dir = corpus_dir / "fixtures"
    if fixtures_dir.exists():
        shutil.rmtree(fixtures_dir)
    fixtures_dir.mkdir(parents=True, exist_ok=True)

    fixtures = []
    for spec in SCENARIOS:
        expected = run_scenario_twice_check(spec, manifest)
        fixture = build_fixture(spec, copy.deepcopy(spec["input"]), expected, manifest)
        rel = fixture_rel_path(spec["id"])
        path = corpus_dir / rel
        write_json_atomic(path, fixture)
        fixtures.append((fixture, rel, path))

    index_entries = []
    category_counts = {category: 0 for category in REQUIRED_CATEGORIES}
    for fixture, rel, path in fixtures:
        category_counts[fixture["category"]] += 1
        index_entries.append(
            {
                "id": fixture["id"],
                "category": fixture["category"],
                "path": rel,
                "sha256": sha256_file(path),
                "input_sha256": fixture["hashes"]["input_sha256"],
                "expected_sha256": fixture["hashes"]["expected_sha256"],
                "provenance_sha256": fixture["hashes"]["provenance_sha256"],
                "oracle_runs": fixture["oracle"]["runs"],
            }
        )
    index_path = corpus_dir / "index.json"
    index = {
        "schema": 1,
        "corpus_id": manifest.get("corpus_id", "bloodpi-pi-1.12.0-v1"),
        "revision": CORPUS_REVISION,
        "generator_version": GENERATOR_VERSION,
        "reference_version": manifest["oracle"]["version"],
        "reference_binary_sha256": manifest["oracle"]["hashes"]["pi_bin_sha256"],
        "fixture_count": len(index_entries),
        "categories": category_counts,
        "fixtures": index_entries,
        "normalization_rules": NORMALIZATION_RULES,
        "network_policy": "reference runs use only loopback mock servers and clean sandboxes; no external network",
        "provenance": "every fixture hash-chains id, category, input, expected, normalization and oracle run metadata",
    }
    write_json_atomic(index_path, index)

    manifest["corpus"] = {
        "revision": CORPUS_REVISION,
        "generator_version": GENERATOR_VERSION,
        "index": "oracle/corpus/index.json",
        "index_sha256": sha256_file(index_path),
        "fixture_count": len(index_entries),
        "categories": category_counts,
        "normalization_rules": sorted(NORMALIZATION_RULES.keys()),
    }
    write_json_atomic(manifest_path, manifest)

    errors = check_corpus(corpus_dir, manifest_path, replay=False)
    if errors:
        for error in errors:
            print(f"corpus error: {error}", file=sys.stderr)
        return 2
    print(
        f"corpus recorded: {len(fixtures)} fixtures across {len(REQUIRED_CATEGORIES)} categories; "
        f"index sha256 {sha256_file(index_path)}; each fixture recorded from 2 identical reference runs"
    )
    return 0


def iter_fixture_files(corpus_dir: Path) -> list[Path]:
    fixtures_dir = corpus_dir / "fixtures"
    if not fixtures_dir.is_dir():
        return []
    return sorted(fixtures_dir.rglob("*.json"))


def check_network(fixture: dict, fixture_id: str) -> list[str]:
    errors: list[str] = []
    live_network = (
        fixture.get("network_required")
        or fixture.get("network") in ("live", True)
        or fixture.get("input", {}).get("network") in ("live", True)
    )
    if live_network:
        errors.append(f"network-dependent fixture: {fixture_id} declares live/network_required input")
    serialized = canonical(fixture.get("input", {}))
    for match in URL_RE.finditer(serialized):
        host = match.group(1)
        host_no_port = host.rsplit(":", 1)[0] if host.count(":") == 1 and not host.startswith("[") else host
        allowed = host.startswith("127.0.0.1") or host.startswith("localhost") or host.startswith("[::1]")
        if not allowed:
            errors.append(
                f"network-dependent fixture: {fixture_id} references external host {host_no_port!r} "
                f"(offline corpus replay only allows loopback mock endpoints)"
            )
            break
    return errors


def check_tui_normalization(fixture: dict, fixture_id: str) -> list[str]:
    errors: list[str] = []
    if fixture.get("category") != "tui":
        return errors
    frame = fixture.get("expected", {}).get("frame")
    if not isinstance(frame, str):
        return [f"unstable field in TUI golden {fixture_id}: expected.frame missing"]
    if HOST_TEMP_RE.search(frame):
        errors.append(
            f"unstable field in TUI golden {fixture_id}: host-specific temp/store path remains; "
            "normalize via sandbox_path/package_root only"
        )
    if TIMESTAMP_RE.search(frame) or TIME_OF_DAY_RE.search(frame):
        errors.append(
            f"unstable field in TUI golden {fixture_id}: volatile timestamp/time remains; "
            "normalize via documented timestamps rule"
        )
    if "\x1b[?25h" in frame or "\x1b[?25l" in frame:
        errors.append(
            f"unstable field in TUI golden {fixture_id}: raw cursor blink sequence remains; "
            "normalize via documented cursor_blink rule"
        )
    if UUID_RE.search(frame):
        errors.append(
            f"unstable field in TUI golden {fixture_id}: volatile session id/UUID remains; "
            "normalize via documented session_ids rule"
        )
    return errors


def check_fixture_provenance(fixture: dict, fixture_id: str, manifest: dict) -> list[str]:
    errors: list[str] = []
    meta = oracle_metadata(manifest)
    oracle = fixture.get("oracle")
    if not isinstance(oracle, dict):
        return [f"forbidden shortcut: fixture {fixture_id} lacks oracle run provenance"]
    required = (
        "generator_version",
        "version",
        "version_output",
        "binary_sha256",
        "node_version",
        "package_json_sha256",
        "runs",
        "identical_runs",
        "command",
    )
    missing = [key for key in required if key not in oracle]
    if missing:
        return [
            f"forbidden shortcut: fixture {fixture_id} oracle run provenance missing {missing[0]!r}"
        ]
    reasons = []
    if oracle["generator_version"] != GENERATOR_VERSION:
        reasons.append("generator_version mismatch")
    if oracle["version"] != meta["version"] or oracle["version_output"] != meta["version_output"]:
        reasons.append("reference version mismatch")
    if oracle["binary_sha256"] != meta["binary_sha256"]:
        reasons.append("oracle binary hash mismatch")
    if oracle["node_version"] != meta["node_version"]:
        reasons.append("node version mismatch")
    if oracle["package_json_sha256"] != meta["package_json_sha256"]:
        reasons.append("oracle package hash mismatch")
    if oracle["runs"] != 2 or oracle["identical_runs"] is not True:
        reasons.append("fixture was not recorded from two identical reference runs")
    manifest_revision = (manifest.get("corpus") or {}).get("revision")
    if fixture.get("manifest_revision") != manifest_revision:
        reasons.append("manifest_revision does not match the recorded corpus revision")
    if reasons:
        errors.append(
            f"forbidden shortcut: fixture {fixture_id} fails oracle provenance: {'; '.join(reasons)}"
        )
    normalization = fixture.get("normalization")
    if not isinstance(normalization, list) or not normalization:
        errors.append(f"forbidden shortcut: fixture {fixture_id} has no documented normalization list")
    else:
        unknown = [rule for rule in normalization if rule not in NORMALIZATION_RULES]
        if unknown:
            errors.append(
                f"forbidden shortcut: fixture {fixture_id} uses undocumented normalization rule {unknown[0]!r}"
            )
    hashes = fixture.get("hashes")
    if not isinstance(hashes, dict):
        errors.append(f"forbidden shortcut: fixture {fixture_id} lacks provenance hashes")
    else:
        expected_hashes = compute_hashes(fixture)
        for key in ("input_sha256", "expected_sha256", "provenance_sha256"):
            if hashes.get(key) != expected_hashes[key]:
                errors.append(
                    f"forbidden shortcut: fixture {fixture_id} {key} mismatch; expected output was altered "
                    f"without a reference run"
                )
                break
    return errors


def load_corpus(corpus_dir: Path) -> tuple[list[tuple[dict, Path, str]], list[str]]:
    errors: list[str] = []
    loaded = []
    for path in iter_fixture_files(corpus_dir):
        try:
            fixture = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"invalid fixture JSON {path}: {exc}")
            continue
        fixture_id = str(fixture.get("id", path.stem))
        loaded.append((fixture, path, fixture_id))
    return loaded, errors


def check_corpus(corpus_dir: Path, manifest_path: Path, replay: bool) -> list[str]:
    manifest = load_manifest(manifest_path)
    meta = oracle_metadata(manifest)
    loaded, errors = load_corpus(corpus_dir)
    if not loaded and not errors:
        return [f"corpus has no fixtures under {corpus_dir / 'fixtures'}"]
    fixture_ids = []
    categories = set()
    for fixture, path, fixture_id in loaded:
        fixture_ids.append(fixture_id)
        expected_fixture_id = f"{fixture.get('category')}/{path.stem}"
        if fixture_id != expected_fixture_id:
            errors.append(
                f"fixture id/path mismatch: {path} declares id {fixture_id!r}, expected {expected_fixture_id!r}"
            )
        categories.add(fixture.get("category"))
        errors.extend(check_network(fixture, fixture_id))
        errors.extend(check_tui_normalization(fixture, fixture_id))
        errors.extend(check_fixture_provenance(fixture, fixture_id, manifest))
        expected_text = canonical(fixture.get("expected", {}))
        if "test-key" in expected_text:
            errors.append(
                f"secret leakage in fixture {fixture_id}: mock api key value appeared in expected output"
            )
        for candidate in ("/tmp/pi-corpus-", "/home/anonymous"):
            if candidate in canonical(fixture):
                errors.append(
                    f"unstable host path in fixture {fixture_id}: literal {candidate!r} must be normalized"
                )
                break
    if len(fixture_ids) != len(set(fixture_ids)):
        errors.append("duplicate fixture id in corpus")
    expected_ids = set(SCENARIO_BY_ID)
    known_ids = set(fixture_ids)
    for missing in sorted(expected_ids - known_ids):
        errors.append(f"missing required golden fixture: {missing}")
    for extra in sorted(known_ids - expected_ids):
        errors.append(
            f"forbidden shortcut: fixture {extra} is not produced by a documented reference recorder scenario"
        )
    for category in REQUIRED_CATEGORIES:
        if category not in categories:
            errors.append(f"missing required corpus category: {category}")
    # Structural checks that are not "forbidden shortcut" but index/manifest drift.
    if errors:
        return errors
    index_path = corpus_dir / "index.json"
    if not index_path.is_file():
        return [f"missing corpus index: {index_path}"]
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"invalid corpus index {index_path}: {exc}"]
    fixture_by_id = {fixture["id"]: (fixture, path) for fixture, path, _ in loaded}
    index_entries = index.get("fixtures", [])
    if len(index_entries) != len(fixture_by_id):
        return [f"corpus index count drift: {len(index_entries)} indexed != {len(fixture_by_id)} on disk"]
    for entry in index_entries:
        fid = entry.get("id")
        if fid not in fixture_by_id:
            errors.append(f"corpus index references missing fixture: {fid}")
            continue
        fixture, path = fixture_by_id[fid]
        rel = fixture_rel_path(fid)
        if entry.get("path") != rel:
            errors.append(f"corpus index path drift for {fid}: {entry.get('path')} != {rel}")
        actual_file_sha = sha256_file(path)
        if entry.get("sha256") != actual_file_sha:
            errors.append(f"corpus fixture hash drift for {fid}: index sha256 {entry.get('sha256')} != {actual_file_sha}")
        for key in ("input_sha256", "expected_sha256", "provenance_sha256"):
            if entry.get(key) != fixture["hashes"].get(key):
                errors.append(f"corpus index {key} drift for {fid}")
        if entry.get("category") != fixture.get("category"):
            errors.append(f"corpus index category drift for {fid}")
        if entry.get("oracle_runs") != fixture["oracle"].get("runs"):
            errors.append(f"corpus index oracle_runs drift for {fid}")
    manifest_corpus = manifest.get("corpus")
    if not isinstance(manifest_corpus, dict):
        errors.append("manifest has no recorded corpus revision metadata")
    else:
        if manifest_corpus.get("index_sha256") != sha256_file(index_path):
            errors.append(
                "manifest corpus index_sha256 drift: manifest revision does not match recorded corpus index"
            )
        if manifest_corpus.get("revision") != index.get("revision"):
            errors.append("manifest corpus revision drift against corpus index")
        if manifest_corpus.get("fixture_count") != len(index_entries):
            errors.append("manifest corpus fixture_count drift against corpus index")
        for category, count in (manifest_corpus.get("categories") or {}).items():
            actual = index.get("categories", {}).get(category)
            if actual != count:
                errors.append(f"manifest corpus category count drift for {category}")
        if manifest_corpus.get("normalization_rules") != sorted(NORMALIZATION_RULES.keys()):
            errors.append("manifest corpus normalization rule list drift")
    if errors:
        return errors
    if replay:
        for spec in SCENARIOS:
            fid = spec["id"]
            if fid not in fixture_by_id:
                continue
            fixture, _ = fixture_by_id[fid]
            fresh, _, _ = run_once(spec, fixture["input"], manifest)
            diff = first_diff(fixture["expected"], fresh)
            if diff:
                return [
                    f"forbidden shortcut or oracle drift: replay mismatch for {fid}: {diff}"
                ]
    return []


def cmd_verify(args) -> int:
    corpus_dir = Path(args.corpus_dir).resolve() if args.corpus_dir else CORPUS_DIR
    manifest_path = Path(args.manifest).resolve() if args.manifest else DEFAULT_MANIFEST
    replay = not args.no_replay
    errors = check_corpus(corpus_dir, manifest_path, replay=replay)
    if errors:
        for error in errors:
            print(f"corpus error: {error}", file=sys.stderr)
        return 2
    loaded, _ = load_corpus(corpus_dir)
    index = json.loads((corpus_dir / "index.json").read_text(encoding="utf-8"))
    mode = "offline replay" if replay else "offline structural"
    print(
        f"corpus verified ({mode}): {len(loaded)} fixtures, {len(index.get('categories', {}))} categories, "
        f"revision {index.get('revision')}, index sha256 {sha256_file(corpus_dir / 'index.json')}"
    )
    return 0


def cmd_selftest(args) -> int:
    test_file = CORPUS_DIR / "tests" / "test_corpus.py"
    if not test_file.is_file():
        fail(f"missing corpus self-test: {test_file}")
    proc = subprocess.run([sys.executable, str(test_file), "-v"], cwd=str(ROOT))
    return proc.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    record = sub.add_parser("record", help="record all fixtures from the frozen oracle")
    record.add_argument("--manifest", default=None)
    record.add_argument("--corpus-dir", default=None)
    verify = sub.add_parser("verify", help="verify corpus offline and replay reference fixtures")
    verify.add_argument("--manifest", default=None)
    verify.add_argument("--corpus-dir", default=None)
    verify.add_argument("--no-replay", action="store_true", help="skip rerunning the frozen reference")
    replay = sub.add_parser("replay", help="verify offline and replay every fixture against the frozen oracle")
    replay.add_argument("--manifest", default=None)
    replay.add_argument("--corpus-dir", default=None)
    replay.set_defaults(no_replay=False)
    selftest = sub.add_parser("selftest", help="run corpus bad-path/happy-path self-tests")
    selftest.add_argument("--manifest", default=None)
    selftest.add_argument("--corpus-dir", default=None)
    args = parser.parse_args()
    if args.command == "record":
        return cmd_record(args)
    if args.command in ("verify", "replay"):
        return cmd_verify(args)
    if args.command == "selftest":
        return cmd_selftest(args)
    return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
