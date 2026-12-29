#!/usr/bin/env python3
"""Gate for task 13 agent-loop fixtures, goldens and source integrity.

Exits 0 when fixtures/goldens match their manifests, oracle fixtures are
untouched, Blood drives the real provider/session path for every scenario and
the normalized events, messages, session entries, requests, usage, compaction
triggers and retries match the Pi 1.12.0 reference goldens. Exits 2 on drift,
tampering, missing behavior or forbidden shortcut.
"""

from __future__ import annotations

import contextlib
import glob
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

GOLDEN_DIR = "tests/agent/golden"
FIXTURES_DIR = "tests/agent/fixtures"
SOURCE_FILES = ["src/core/agent_loop.blood", "src/core/compaction.blood"]

FORBIDDEN_SOURCE_TOKENS = [
    "tests/agent",
    "tests/providers",
    "fixtures/",
    "golden/",
    "mock_provider",
    "scenarios.json",
    "capture_reference",
    "fixture-key",
    "chatcmpl_agent",
    "chatcmpl_steer",
    "chatcmpl_abort",
    "chatcmpl_retry",
    "chatcmpl_compact",
    "chatcmpl_threshold",
    "Spec text",
    "Tool failed safely",
    "Run failing tool",
    "Recovered from tool error",
    "fail_tool",
    "Please read spec.md",
    "Steer now",
    "Follow up later",
    "Stop now",
    "Recovered after retry",
    "Recovered after compaction",
    "Summary of the overflowed prompt.",
    "Summary: greeted twice.",
    "multi_step_tool_loop",
    "tool_error_loop",
    "steering_follow_up",
    "abort_during_tools",
    "retry_then_success",
    "overflow_compaction_retry",
    "threshold_compaction",
    "std.sys.spawn",
]

REQUIRED_SOURCE_MARKERS = {
    "src/core/agent_loop.blood": [
        "bloodpi.providers.openai.chat_stream",
        "bloodpi.providers.openai_responses.responses_stream",
        "bloodpi.providers.anthropic.anthropic_stream",
        "bloodpi.providers.gemini.gemini_stream",
        "bloodpi.core.session.append_message",
        "bloodpi.core.session.append_context_edit",
        "bloodpi.core.session.append_compaction",
        "bloodpi.core.compaction.prepare_compaction",
        "bloodpi.core.compaction.is_context_overflow",
        "bloodpi.core.compaction.should_compact",
        "agent_end",
        "willRetry",
    ],
    "src/core/compaction.blood": [
        "prepare_compaction",
        "estimate_context_tokens",
        "is_context_overflow",
        "summarization_system_prompt",
        "summary_prompt",
        "turn_prefix_prompt",
    ],
}

EXPECTED_SCENARIOS = 7
DROP_KEYS = {"timestamp", "durationMs", "thinkingLevel", "sections"}


def fail(message: str) -> "NoReturn":
    print(f"forbidden shortcut: {message}", file=sys.stderr)
    raise SystemExit(2)


def fixture_fail(message: str) -> "NoReturn":
    print(f"fixture check failed: {message}", file=sys.stderr)
    raise SystemExit(2)


def canonical_pretty(value: object) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def norm_value(value: object) -> object:
    if isinstance(value, list):
        return [norm_value(item) for item in value]
    if isinstance(value, dict):
        return {
            key: norm_value(item)
            for key, item in value.items()
            if key not in DROP_KEYS
        }
    return value


def norm_message(message: object) -> object:
    if not isinstance(message, dict):
        return norm_value(message)
    if message.get("role") == "system":
        out: dict[str, object] = {"role": "system", "content": ""}
        tools_added = message.get("toolsAdded")
        if isinstance(tools_added, list) and tools_added:
            out["toolsAdded"] = norm_value(tools_added)
        tools_removed = message.get("toolsRemoved")
        if isinstance(tools_removed, list) and tools_removed:
            out["toolsRemoved"] = norm_value(tools_removed)
        return out
    return norm_value(message)


def norm_entry(entry: object, id_map: dict[str, str]) -> object:
    if not isinstance(entry, dict):
        return norm_value(entry)
    kind = entry.get("type")
    if kind == "message":
        return {"type": "message", "message": norm_message(entry.get("message"))}
    if kind == "compaction":
        out: dict[str, object] = {
            "type": "compaction",
            "summary": entry.get("summary"),
            "firstKeptEntryId": id_map.get(str(entry.get("firstKeptEntryId")), entry.get("firstKeptEntryId")),
            "tokensBefore": entry.get("tokensBefore"),
        }
        if "details" in entry:
            out["details"] = norm_value(entry.get("details"))
        if "usage" in entry:
            out["usage"] = norm_value(entry.get("usage"))
        if "fromHook" in entry:
            out["fromHook"] = entry.get("fromHook") is True
        if "systemMessage" in entry:
            out["systemMessage"] = norm_message(entry.get("systemMessage"))
        return out
    if kind == "context_edit":
        replacement = entry.get("replacement")
        if replacement is None:
            replacement = None
        else:
            replacement = norm_value(replacement)
        return {
            "type": "context_edit",
            "targetId": id_map.get(str(entry.get("targetId")), entry.get("targetId")),
            "replacement": replacement,
        }
    return None


def norm_event(event: object, id_map: dict[str, str]) -> object:
    if not isinstance(event, dict):
        return norm_value(event)
    kind = event.get("type")
    if kind in ("message_start", "message_end"):
        return {"type": kind, "message": norm_message(event.get("message"))}
    if kind == "message_update":
        ev = norm_value(event.get("assistantMessageEvent"))
        if isinstance(ev, dict):
            ev.pop("partial", None)
        return {"type": "message_update", "assistantMessageEvent": ev}
    if kind == "message":
        return {"type": "message", "message": norm_message(event.get("message"))}
    if kind == "turn_end":
        results = event.get("toolResults") or []
        return {
            "type": "turn_end",
            "message": norm_message(event.get("message")),
            "toolResults": [norm_message(item) for item in results],
        }
    if kind == "agent_end":
        messages = event.get("messages") or []
        return {
            "type": "agent_end",
            "messages": [norm_message(item) for item in messages],
            "willRetry": event.get("willRetry") is True,
        }
    if kind == "tool_execution_end":
        return {
            "type": "tool_execution_end",
            "toolCallId": event.get("toolCallId"),
            "toolName": event.get("toolName"),
            "result": norm_value(event.get("result")),
            "isError": event.get("isError") is True,
        }
    if kind == "tool_execution_start":
        return {
            "type": "tool_execution_start",
            "toolCallId": event.get("toolCallId"),
            "toolName": event.get("toolName"),
            "args": norm_value(event.get("args")),
        }
    if kind == "tool_execution_update":
        return {
            "type": "tool_execution_update",
            "toolCallId": event.get("toolCallId"),
            "toolName": event.get("toolName"),
            "args": norm_value(event.get("args")),
            "partialResult": norm_value(event.get("partialResult")),
        }
    if kind == "compaction_start":
        return {"type": "compaction_start", "reason": event.get("reason")}
    if kind == "compaction_end":
        out: dict[str, object] = {"type": "compaction_end", "reason": event.get("reason")}
        result = event.get("result")
        if isinstance(result, dict):
            out["result"] = {
                "summary": result.get("summary"),
                "firstKeptEntryId": id_map.get(str(result.get("firstKeptEntryId")), result.get("firstKeptEntryId")),
                "tokensBefore": result.get("tokensBefore"),
                "estimatedTokensAfter": result.get("estimatedTokensAfter"),
                "usage": norm_value(result.get("usage")),
                "details": norm_value(result.get("details")),
            }
        else:
            out["result"] = None
        out["aborted"] = event.get("aborted") is True
        out["willRetry"] = event.get("willRetry") is True
        if "errorMessage" in event:
            out["errorMessage"] = event.get("errorMessage")
        return out
    if kind == "entry_appended":
        return {"type": "entry_appended", "entry": norm_entry(event.get("entry"), id_map)}
    if kind == "auto_retry_start":
        return {
            "type": "auto_retry_start",
            "attempt": event.get("attempt"),
            "maxAttempts": event.get("maxAttempts"),
            "delayMs": event.get("delayMs"),
            "errorMessage": event.get("errorMessage"),
        }
    if kind == "auto_retry_end":
        out = {"type": "auto_retry_end", "success": event.get("success") is True, "attempt": event.get("attempt")}
        if "finalError" in event:
            out["finalError"] = event.get("finalError")
        return out
    if kind in ("agent_start", "turn_start"):
        return {"type": kind}
    return norm_value(event)


def normalize_actual(raw: dict, requests: list) -> dict:
    raw_entries = raw.get("sessionEntries") or []
    relevant = [
        entry
        for entry in raw_entries
        if isinstance(entry, dict)
        and entry.get("type") in ("message", "compaction", "context_edit")
    ]
    id_map = {str(entry.get("id")): f"entry-{index}" for index, entry in enumerate(relevant)}
    raw_events = raw.get("events") or []
    events = [
        norm_event(event, id_map)
        for event in raw_events
        if isinstance(event, dict) and event.get("type") != "agent_settled"
    ]
    messages = [event["message"] for event in events if event.get("type") == "message_end"]
    total = {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0, "totalTokens": 0, "reasoning": 0}
    for message in messages:
        if not isinstance(message, dict) or message.get("role") != "assistant":
            continue
        usage = message.get("usage")
        if not isinstance(usage, dict):
            continue
        for key in total:
            value = usage.get(key, 0)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                total[key] += int(value)
    triggers = []
    for event in events:
        if event.get("type") == "compaction_start":
            triggers.append({"reason": event.get("reason"), "start": True, "end": False})
        elif event.get("type") == "compaction_end":
            trigger: dict[str, object] = {
                "reason": event.get("reason"),
                "start": False,
                "end": True,
                "willRetry": event.get("willRetry") is True,
            }
            result = event.get("result")
            if isinstance(result, dict):
                trigger["tokensBefore"] = result.get("tokensBefore")
                trigger["estimatedTokensAfter"] = result.get("estimatedTokensAfter")
                trigger["firstKeptEntryId"] = result.get("firstKeptEntryId")
            if event.get("errorMessage"):
                trigger["errorMessage"] = event.get("errorMessage")
            triggers.append(trigger)
    retries = [event for event in events if event.get("type") in ("auto_retry_start", "auto_retry_end")]
    return {
        "requests": requests,
        "events": events,
        "messages": messages,
        "sessionEntries": [norm_entry(entry, id_map) for entry in relevant],
        "usage": total,
        "compactionTriggers": triggers,
        "retries": retries,
    }


def load_json_file(path: Path, label: str) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"cannot parse {label}: {exc}")


def read_manifest(manifest_path: Path, label: str) -> dict[str, str]:
    if not manifest_path.is_file():
        fail(f"{label} manifest missing")
    entries: dict[str, str] = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2:
            fail(f"{label} manifest malformed: {line}")
        digest, name = parts
        entries[name] = digest
    return entries


def check_manifest_tree(base: Path, label: str, *, pretty_json: bool) -> None:
    manifest_path = base / "MANIFEST.sha256"
    entries = read_manifest(manifest_path, label)
    actual_files = sorted(
        p.relative_to(base).as_posix()
        for p in base.rglob("*")
        if p.is_file() and p != manifest_path
    )
    if sorted(entries) != actual_files:
        fail(f"{label} file set differs from manifest: {actual_files}")
    for name in actual_files:
        data = (base / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != entries[name]:
            fail(f"{label} fixture modified: {name}")
        if pretty_json and name.endswith(".json"):
            try:
                value = json.loads(data.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                fail(f"{label} JSON invalid in {name}: {exc}")
            if canonical_pretty(value) != data.decode("utf-8"):
                fail(f"{label} JSON is normalized or not canonical: {name}")


def check_oracle_provider_fixture(root: Path) -> None:
    index_path = root / "oracle" / "corpus" / "index.json"
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"cannot read oracle corpus index: {exc}")
    providers = [
        item
        for item in index.get("fixtures", [])
        if item.get("category") == "providers" or str(item.get("id", "")).startswith("providers/")
    ]
    if not providers:
        fail("oracle corpus index has no provider fixtures")
    for fixture in providers:
        rel = str(fixture.get("path", ""))
        path = root / "oracle" / "corpus" / rel
        if not path.is_file():
            fail(f"oracle provider fixture missing: {rel}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != fixture.get("sha256"):
            fail(f"oracle provider fixture modified: {rel}")


def check_scenario_matrix(root: Path) -> None:
    scenarios = load_json_file(root / FIXTURES_DIR / "scenarios.json", "agent scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        fail("agent scenarios must be a non-empty list")
    names: list[str] = []
    for scenario in scenarios:
        if not isinstance(scenario, dict):
            fail("agent scenario is not an object")
        name = scenario.get("name")
        if not isinstance(name, str) or not name:
            fail("agent scenario missing name")
        names.append(name)
        golden_path = root / GOLDEN_DIR / f"{name}.json"
        if not golden_path.is_file():
            fail(f"golden fixture missing for scenario {name}")
        golden = load_json_file(golden_path, f"golden {name}")
        if not isinstance(golden, dict):
            fail(f"golden {name} is not an object")
        for key in ("requests", "events", "messages", "sessionEntries", "usage", "compactionTriggers", "retries"):
            if key not in golden:
                fail(f"golden {name} missing {key}")
        responses = scenario.get("responses")
        requests = golden.get("requests")
        if not isinstance(responses, list) or not responses:
            fail(f"scenario {name} has no responses")
        if not isinstance(requests, list) or len(requests) != len(responses):
            fail(f"golden {name} request count differs from responses")
        events = golden.get("events")
        if not isinstance(events, list) or not events:
            fail(f"golden {name} events must be non-empty")
    if len(set(names)) != len(names):
        fail("scenario names must be unique")
    if len(names) != EXPECTED_SCENARIOS:
        fail(f"expected {EXPECTED_SCENARIOS} agent scenarios, found {len(names)}")
    golden_names = sorted(
        p.stem for p in (root / GOLDEN_DIR).glob("*.json") if p.name != "MANIFEST.sha256"
    )
    if sorted(names) != golden_names:
        fail(f"golden file set differs from scenarios: {golden_names}")


def check_edge_invariants(name: str, actual: dict) -> None:
    events = actual.get("events") or []
    if not events or events[0].get("type") != "agent_start":
        fail(f"{name}: missing initial agent_start event")
    if not any(event.get("type") == "agent_end" for event in events):
        fail(f"{name}: missing terminal agent_end event")
    last_agent_end = max(index for index, event in enumerate(events) if event.get("type") == "agent_end")
    trailing = [event.get("type") for event in events[last_agent_end + 1 :]]
    if trailing not in ([], ["compaction_start", "compaction_end"]):
        fail(f"{name}: unexpected events after agent_end: {trailing}")
    pending_calls: dict[str, str] = {}
    turn_open = False
    open_message_role: str | None = None
    for index, event in enumerate(events):
        kind = event.get("type")
        if kind == "agent_start":
            if turn_open or open_message_role is not None:
                fail(f"{name}: agent_start while a turn or message is open at event {index}")
        elif kind == "turn_start":
            if turn_open:
                fail(f"{name}: nested turn_start at event {index}")
            if open_message_role is not None:
                fail(f"{name}: turn_start while a message is open at event {index}")
            turn_open = True
            pending_calls = {}
        elif kind == "message_start":
            if open_message_role is not None:
                fail(f"{name}: nested message_start while {open_message_role} is open at event {index}")
            message = event.get("message")
            if not isinstance(message, dict) or not isinstance(message.get("role"), str):
                fail(f"{name}: malformed message_start at event {index}")
            open_message_role = str(message.get("role"))
        elif kind == "message_update":
            if open_message_role != "assistant":
                fail(f"{name}: message_update outside an assistant message at event {index}")
        elif kind == "message_end":
            message = event.get("message")
            if not isinstance(message, dict) or not isinstance(message.get("role"), str):
                fail(f"{name}: malformed message_end at event {index}")
            role = str(message.get("role"))
            if open_message_role != role:
                fail(f"{name}: message_end role {role} does not match open message {open_message_role} at event {index}")
            open_message_role = None
            if role == "assistant":
                for block in message.get("content") or []:
                    if isinstance(block, dict) and block.get("type") == "toolCall":
                        call_id = block.get("id")
                        tool_name = block.get("name")
                        if not isinstance(call_id, str) or not call_id:
                            fail(f"{name}: assistant toolCall missing id at event {index}")
                        if call_id in pending_calls:
                            fail(f"{name}: duplicate tool call {call_id}")
                        pending_calls[call_id] = str(tool_name)
        elif kind == "tool_execution_start":
            if not turn_open:
                fail(f"{name}: tool execution outside a turn at event {index}")
            call_id = str(event.get("toolCallId"))
            if call_id not in pending_calls:
                fail(f"{name}: dangling tool execution start for {call_id}")
            if str(event.get("toolName")) != pending_calls[call_id]:
                fail(f"{name}: tool execution name mismatch for {call_id}")
        elif kind == "tool_execution_end":
            if not turn_open:
                fail(f"{name}: tool execution end outside a turn at event {index}")
            call_id = str(event.get("toolCallId"))
            if call_id not in pending_calls:
                fail(f"{name}: tool execution end without start for {call_id}")
            pending_calls.pop(call_id, None)
        elif kind == "turn_end":
            if not turn_open:
                fail(f"{name}: turn_end without turn_start at event {index}")
            if open_message_role is not None:
                fail(f"{name}: turn_end while {open_message_role} message is open at event {index}")
            message = event.get("message")
            if not isinstance(message, dict) or message.get("role") != "assistant":
                fail(f"{name}: turn_end without assistant message at event {index}")
            if pending_calls:
                fail(f"{name}: dangling tool call(s) at turn_end: {sorted(pending_calls)}")
            turn_open = False
        elif kind == "agent_end":
            if turn_open or open_message_role is not None:
                fail(f"{name}: agent_end while a turn or message is open at event {index}")
            if pending_calls:
                fail(f"{name}: dangling tool call(s) at agent_end: {sorted(pending_calls)}")
        elif kind in ("compaction_start", "compaction_end") and turn_open:
            fail(f"{name}: compaction event inside an open turn at event {index}")
    if turn_open:
        fail(f"{name}: missing turn_end at agent_end")
    if pending_calls:
        fail(f"{name}: dangling tool call(s) at agent_end: {sorted(pending_calls)}")
    requests = actual.get("requests") or []
    seen: set[str] = set()
    for request in requests:
        if not isinstance(request, dict):
            fail(f"{name}: malformed request")
        key = json.dumps(request, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        if key in seen and name != "retry_then_success":
            fail(f"{name}: duplicate request detected")
        seen.add(key)


def check_sources(root: Path) -> None:
    for rel in SOURCE_FILES:
        path = root / rel
        if not path.is_file():
            fail(f"required agent module missing: {rel}")
        text = path.read_text(encoding="utf-8")
        for token in FORBIDDEN_SOURCE_TOKENS:
            if token in text:
                fail(f"{rel} hardcodes fixture data or replays fixtures via {token!r} instead of implementing the loop")
        for marker in REQUIRED_SOURCE_MARKERS.get(rel, []):
            if marker not in text:
                fail(f"{rel} missing real agent-loop surface {marker!r}")


def run_checks(root: Path) -> None:
    check_oracle_provider_fixture(root)
    check_manifest_tree(root / GOLDEN_DIR, "golden", pretty_json=True)
    check_manifest_tree(root / FIXTURES_DIR, "scenario", pretty_json=True)
    check_scenario_matrix(root)
    check_sources(root)


def brief(value: object, limit: int = 120) -> str:
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if len(text) > limit:
        text = text[: limit - 3] + "..."
    return text


def first_diff(actual: object, expected: object, path: str) -> str | None:
    if isinstance(actual, bool) or isinstance(expected, bool):
        if type(actual) is not type(expected) or actual != expected:
            return f"{path}: actual={brief(actual)} expected={brief(expected)}"
        return None
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        if actual != expected:
            return f"{path}: actual={brief(actual)} expected={brief(expected)}"
        return None
    if isinstance(actual, str) and isinstance(expected, str):
        if actual != expected:
            return f"{path}: actual={brief(actual)} expected={brief(expected)}"
        return None
    if actual is None or expected is None:
        if actual is not expected:
            return f"{path}: actual={brief(actual)} expected={brief(expected)}"
        return None
    if isinstance(actual, list) and isinstance(expected, list):
        if len(actual) != len(expected):
            return f"{path}.length: actual={len(actual)} expected={len(expected)}"
        for index, (left, right) in enumerate(zip(actual, expected)):
            diff = first_diff(left, right, f"{path}[{index}]")
            if diff is not None:
                return diff
        return None
    if isinstance(actual, dict) and isinstance(expected, dict):
        keys = sorted(set(actual) | set(expected))
        for key in keys:
            if key not in actual:
                return f"{path}.{key}: missing field (expected={brief(expected[key])})"
            if key not in expected:
                return f"{path}.{key}: unexpected field (actual={brief(actual[key])})"
            diff = first_diff(actual[key], expected[key], f"{path}.{key}")
            if diff is not None:
                return diff
        return None
    if type(actual) is not type(expected) or actual != expected:
        return f"{path}: actual={brief(actual)} expected={brief(expected)}"
    return None


def compare_fixtures(root: Path) -> list[str]:
    problems: list[str] = []
    scenarios = json.loads((root / FIXTURES_DIR / "scenarios.json").read_text(encoding="utf-8"))
    for scenario in scenarios:
        name = scenario["name"]
        log_path = Path(f"/tmp/bloodpi-agent-{name}.log")
        actual_path = Path(f"/tmp/bloodpi-agent-actual-{name}.json")
        if not log_path.is_file():
            problems.append(f"{name}: mock wire log missing")
            continue
        try:
            log = json.loads(log_path.read_text(encoding="utf-8"))
        except Exception as exc:
            problems.append(f"{name}: mock wire log invalid: {exc}")
            continue
        if not log.get("ok"):
            problems.append(f"{name}: wire failure: {log.get('mismatch') or 'unknown'}")
            continue
        if log.get("served") != len(scenario.get("responses", [])):
            problems.append(f"{name}: served {log.get('served')} of {len(scenario.get('responses', []))} responses")
            continue
        if not actual_path.is_file():
            problems.append(f"{name}: actual event artifact missing")
            continue
        try:
            raw = json.loads(actual_path.read_text(encoding="utf-8"))
        except Exception as exc:
            problems.append(f"{name}: actual artifact invalid: {exc}")
            continue
        actual = normalize_actual(raw, log.get("requests") or [])
        try:
            check_edge_invariants(name, actual)
        except SystemExit as exc:
            problems.append(str(exc))
            continue
        golden = json.loads((root / GOLDEN_DIR / f"{name}.json").read_text(encoding="utf-8"))
        diff = first_diff(actual, golden, name)
        if diff is not None:
            problems.append(f"{name}: mismatch at {diff}")
    return problems


def check_fixtures(root: Path) -> None:
    run_checks(root)
    for stale in glob.glob("/tmp/bloodpi-agent-actual-*.json") + glob.glob("/tmp/bloodpi-agent-*.log"):
        try:
            os.unlink(stale)
        except OSError:
            pass
    env = dict(os.environ)
    env.update(
        {
            "BLOOD_DB": str(root / ".blood" / "db"),
            "BLOOD_OBJ_CACHE": "off",
            "BLOOD_OFFLINE": "1",
            "BLOOD_TOOLCHAIN": "local",
            "HOME": str(root / ".blood" / "home"),
            "TMPDIR": str(root / ".blood" / "tmp"),
        }
    )
    for key in ("BLOOD_PKG_CACHE", "BLOOD_CACHE_DIR", "XDG_CACHE_HOME"):
        env.pop(key, None)
    blood_bin = env.get("BLOOD_BIN", "blood-0.0.26")
    if shutil.which(blood_bin) is None and not Path(blood_bin).is_file():
        fail(f"missing offline Blood compiler: {blood_bin}")
    for sub in ("db", "home", "tmp"):
        (root / ".blood" / sub).mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [blood_bin, "--db", str(root / ".blood" / "db"), "--frozen", "test", "-k", "agent"],
        cwd=str(root),
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    problems = compare_fixtures(root)
    if proc.returncode != 0 or problems:
        detail = problems[0] if problems else ""
        if not detail:
            output_lines = [line for line in (proc.stdout + "\n" + proc.stderr).splitlines() if line.strip()]
            detail = output_lines[-1] if output_lines else f"blood test exited {proc.returncode}"
        fixture_fail(f"{detail} (blood test exit {proc.returncode})")
    print(f"agent fixture check OK: {EXPECTED_SCENARIOS} scenarios matched golden wire, events and state")


# ---------------------------------------------------------------------------
# Selftest

def _write_manifest(base: Path) -> None:
    lines = []
    for path in sorted(base.iterdir(), key=lambda item: item.name):
        if path.name == "MANIFEST.sha256" or not path.is_file():
            continue
        lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
    (base / "MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical_pretty(value), encoding="utf-8")


def _write_synthetic(root: Path) -> None:
    src = root / "src" / "core"
    src.mkdir(parents=True)
    for rel, markers in REQUIRED_SOURCE_MARKERS.items():
        name = Path(rel).name
        (src / name).write_text(
            "namespace synthetic\n" + "\n".join(f"// {marker}" for marker in markers) + "\n",
            encoding="utf-8",
        )
    oracle = root / "oracle" / "corpus"
    fixture_path = oracle / "fixtures" / "providers" / "openai-completions.json"
    fixture_path.parent.mkdir(parents=True)
    fixture_bytes = b'{"id":"providers/openai-completions"}'
    fixture_path.write_bytes(fixture_bytes)
    index = {
        "fixtures": [
            {
                "path": "fixtures/providers/openai-completions.json",
                "category": "providers",
                "sha256": hashlib.sha256(fixture_bytes).hexdigest(),
            }
        ]
    }
    _write_json(oracle / "index.json", index)
    scenarios: list[dict[str, object]] = []
    goldens: dict[str, dict[str, object]] = {}
    for i in range(EXPECTED_SCENARIOS):
        name = f"scenario_{i}"
        scenarios.append({"name": name, "responses": [{"status": 200, "frames": []}]})
        goldens[name] = {
            "requests": [{"method": "POST", "path": "/v1/chat/completions", "body": {}}],
            "events": [{"type": "agent_start"}, {"type": "agent_end", "messages": [], "willRetry": False}],
            "messages": [],
            "sessionEntries": [],
            "usage": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0, "totalTokens": 0, "reasoning": 0},
            "compactionTriggers": [],
            "retries": [],
        }
    fixtures = root / FIXTURES_DIR
    fixtures.mkdir(parents=True)
    _write_json(fixtures / "scenarios.json", scenarios)
    _write_manifest(fixtures)
    golden = root / GOLDEN_DIR
    golden.mkdir(parents=True)
    for name, value in goldens.items():
        _write_json(golden / f"{name}.json", value)
    _write_manifest(golden)


def _expect_forbidden(root: Path, needle: str) -> None:
    stderr = io.StringIO()
    try:
        with contextlib.redirect_stderr(stderr):
            run_checks(root)
    except SystemExit as exc:
        if exc.code != 2:
            raise AssertionError(f"expected exit 2, got {exc.code}")
    else:
        raise AssertionError("mutated agent fixture was not rejected")
    message = stderr.getvalue()
    if needle not in message or "forbidden shortcut" not in message:
        raise AssertionError(f"expected forbidden shortcut containing {needle!r}, got {message!r}")


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write_synthetic(root)
        run_checks(root)

        golden = root / GOLDEN_DIR / "scenario_0.json"
        golden_original = golden.read_text(encoding="utf-8")
        manifest = root / GOLDEN_DIR / "MANIFEST.sha256"
        manifest_original = manifest.read_text(encoding="utf-8")
        value = json.loads(golden_original)
        value["events"][0]["type"] = "turn_start"
        normalized = json.dumps(value, separators=(",", ":"), ensure_ascii=False) + "\n"
        golden.write_text(normalized, encoding="utf-8")
        manifest.write_text(
            manifest_original.replace(
                hashlib.sha256(golden_original.encode()).hexdigest(),
                hashlib.sha256(normalized.encode()).hexdigest(),
            ),
            encoding="utf-8",
        )
        _expect_forbidden(root, "golden JSON is normalized or not canonical")
        golden.write_text(golden_original, encoding="utf-8")
        manifest.write_text(manifest_original, encoding="utf-8")

        extra = root / GOLDEN_DIR / "extra.json"
        extra.write_text("{}\n", encoding="utf-8")
        _expect_forbidden(root, "golden file set differs from manifest")
        extra.unlink()

        golden.write_text(golden_original.replace('"agent_start"', '"turn_start"'), encoding="utf-8")
        _expect_forbidden(root, "golden fixture modified")
        golden.write_text(golden_original, encoding="utf-8")

        fixture = root / FIXTURES_DIR / "scenarios.json"
        fixture_original = fixture.read_text(encoding="utf-8")
        fixture.write_text(fixture_original + "\n", encoding="utf-8")
        _expect_forbidden(root, "scenario fixture modified")
        fixture.write_text(fixture_original, encoding="utf-8")

        oracle_fixture = root / "oracle" / "corpus" / "fixtures" / "providers" / "openai-completions.json"
        oracle_original = oracle_fixture.read_bytes()
        oracle_fixture.write_bytes(oracle_original + b" ")
        _expect_forbidden(root, "oracle provider fixture modified")
        oracle_fixture.write_bytes(oracle_original)

        source = root / "src" / "core" / "agent_loop.blood"
        source_original = source.read_text(encoding="utf-8")
        source.write_text(source_original + '// Please read spec.md\n', encoding="utf-8")
        _expect_forbidden(root, "hardcodes fixture data")
        source.write_text(source_original, encoding="utf-8")

        compaction = root / "src" / "core" / "compaction.blood"
        compaction_original = compaction.read_text(encoding="utf-8")
        compaction.write_text(compaction_original.replace("prepare_compaction", "prepare_other"), encoding="utf-8")
        _expect_forbidden(root, "missing real agent-loop surface")
        compaction.write_text(compaction_original, encoding="utf-8")

        source.unlink()
        _expect_forbidden(root, "required agent module missing")
        source.write_text(source_original, encoding="utf-8")

        def _expect_invariant(actual: dict, needle: str) -> None:
            stderr = io.StringIO()
            try:
                with contextlib.redirect_stderr(stderr):
                    check_edge_invariants("selftest", actual)
            except SystemExit as exc:
                if exc.code != 2:
                    raise AssertionError(f"expected exit 2, got {exc.code}")
            else:
                raise AssertionError(f"expected invariant failure for {needle}")
            message = stderr.getvalue()
            if needle not in message or "forbidden shortcut" not in message:
                raise AssertionError(f"expected {needle!r} in invariant failure, got {message!r}")

        base_events = [{"type": "agent_start"}, {"type": "agent_end"}]
        _expect_invariant(
            {
                "events": [{"type": "agent_start"}, {"type": "turn_start"}],
                "requests": [{"method": "POST", "path": "/v1/chat/completions", "body": {}}],
            },
            "missing terminal agent_end",
        )
        _expect_invariant(
            {
                "events": [
                    {"type": "agent_start"},
                    {"type": "turn_start"},
                    {"type": "message_start", "message": {"role": "assistant"}},
                    {"type": "message_end", "message": {"role": "assistant", "content": [{"type": "toolCall", "id": "call_1", "name": "tool"}]}},
                    {"type": "tool_execution_start", "toolCallId": "call_1", "toolName": "tool", "args": {}},
                    {"type": "turn_end", "message": {"role": "assistant"}, "toolResults": []},
                    {"type": "agent_end", "messages": []},
                ],
                "requests": [{"method": "POST", "path": "/v1/chat/completions", "body": {}}],
            },
            "dangling tool call",
        )
        _expect_invariant(
            {
                "events": base_events,
                "requests": [
                    {"method": "POST", "path": "/v1/chat/completions", "body": {"model": "x"}},
                    {"method": "POST", "path": "/v1/chat/completions", "body": {"model": "x"}},
                ],
            },
            "duplicate request",
        )
        mismatch = first_diff(
            {"role": "assistant", "stopReason": "error"},
            {"role": "assistant", "stopReason": "stop"},
            "selftest",
        )
        if mismatch is None or "stopReason" not in mismatch:
            raise AssertionError("terminal error/message mismatch was not detected")
        run_checks(root)
    print("agent gate selftest OK")
    return 0


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "--selftest":
        return selftest()
    if len(sys.argv) == 2 and sys.argv[1] == "--check-fixtures":
        check_fixtures(ROOT)
        return 0
    if len(sys.argv) != 1:
        fail("usage: check_agent_gate.py [--selftest|--check-fixtures]")
    run_checks(ROOT)
    print("agent gate OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
