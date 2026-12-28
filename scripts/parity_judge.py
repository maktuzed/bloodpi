#!/usr/bin/env python3
"""Deterministic parity judge for the frozen bloodpi oracle corpus.

Compares a candidate (executable or offline candidate output map) against the
recorded golden fixtures, applies only the documented normalization rules and
exits 0 on full match or 2 on the first semantic mismatch.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CORPUS_DIR = ROOT / "oracle" / "corpus"
DEFAULT_MANIFEST = ROOT / "oracle" / "manifest.json"
CORPUS_TOOL_DIR = ROOT / "oracle" / "corpus"
if str(CORPUS_TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(CORPUS_TOOL_DIR))
import corpus_tool  # noqa: E402

NORMALIZATION_INVARIANT = "normalization removes only documented non-deterministic fields"
FIELD_ORDER = (
    "exit_code",
    "stdout",
    "stderr",
    "frame",
    "files",
    "wire",
    "error_class",
)
ALLOWED_OUTPUT_FIELDS = set(FIELD_ORDER) | {"invariants"}


class JudgeFailure(Exception):
    def __init__(self, message: str, category: str = "input", field: str = "", invariant: str = "", fixture_id: str = "", fixture_category: str = "", detail: str = ""):
        super().__init__(message)
        self.message = message
        self.category = category
        self.field = field
        self.invariant = invariant
        self.fixture_id = fixture_id
        self.fixture_category = fixture_category
        self.detail = detail


def judge_error(message: str) -> None:
    print(f"parity judge error: {message}", file=sys.stderr)
    raise SystemExit(2)


def load_json_file(path: Path, label: str) -> Any:
    if not path.is_file():
        judge_error(f"missing {label}: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        judge_error(f"invalid {label} {path}: {exc}")


def fixture_key(fixture: dict) -> str:
    return str(fixture.get("id") or "<unknown>")


def fixture_invariant(fixture: dict) -> str:
    invariants = fixture.get("expected", {}).get("invariants")
    if isinstance(invariants, list) and invariants:
        return str(invariants[0])
    return f"fixture {fixture_key(fixture)} matches the frozen oracle golden output"


def fixture_category(fixture: dict) -> str:
    return str(fixture.get("category") or "<unknown>")


def load_corpus_fixtures(corpus_dir: Path) -> list[dict]:
    fixtures_dir = corpus_dir / "fixtures"
    if not fixtures_dir.is_dir():
        judge_error(f"missing corpus fixtures directory: {fixtures_dir}")
    fixtures: list[dict] = []
    for path in sorted(fixtures_dir.glob("*/*.json")):
        data = load_json_file(path, "fixture")
        if not isinstance(data, dict):
            judge_error(f"fixture is not a JSON object: {path}")
        fixtures.append(data)
    if not fixtures:
        judge_error(f"no fixtures found under {fixtures_dir}")
    return fixtures


def validate_fixture(fixture: dict) -> None:
    fid = fixture_key(fixture)
    cat = fixture_category(fixture)
    if not isinstance(fixture.get("id"), str) or not fixture["id"]:
        judge_error("fixture is missing a string id")
    if not isinstance(fixture.get("category"), str) or not fixture["category"]:
        judge_error(f"fixture {fid} is missing a string category")
    if not isinstance(fixture.get("input"), dict):
        judge_error(f"fixture {fid} is missing input object")
    if not isinstance(fixture.get("expected"), dict):
        judge_error(f"fixture {fid} is missing expected object")
    rules = fixture.get("normalization")
    if not isinstance(rules, list) or not rules or not all(isinstance(r, str) for r in rules):
        raise JudgeFailure(
            f"fixture {fid} has missing or invalid normalization rules",
            category="normalization",
            field="normalization",
            invariant=NORMALIZATION_INVARIANT,
            fixture_id=fid,
            fixture_category=cat,
            detail="missing or invalid normalization rules list",
        )
    if len(rules) != len(set(rules)):
        raise JudgeFailure(
            f"fixture {fid} has duplicate normalization rules",
            category="normalization",
            field="normalization",
            invariant=NORMALIZATION_INVARIANT,
            fixture_id=fid,
            fixture_category=cat,
            detail=f"duplicate normalization rules: {rules!r}",
        )
    unknown = [rule for rule in rules if rule not in corpus_tool.NORMALIZATION_RULES]
    if unknown:
        raise JudgeFailure(
            f"fixture {fid} uses undocumented normalization rule {unknown[0]!r}",
            category="normalization",
            field="normalization",
            invariant=NORMALIZATION_INVARIANT,
            fixture_id=fid,
            fixture_category=cat,
            detail=(
                f"forbidden shortcut: unsupported normalization rule {unknown[0]!r}; "
                f"documented rules are {sorted(corpus_tool.NORMALIZATION_RULES)}"
            ),
        )


def select_fixtures(fixtures: list[dict], fixture_ids: list[str], categories: list[str]) -> list[dict]:
    by_id = {fixture_key(fixture): fixture for fixture in fixtures}
    if fixture_ids:
        unknown_ids = sorted(set(fixture_ids) - set(by_id))
        if unknown_ids:
            judge_error(f"unknown fixture id: {unknown_ids[0]}")
        selected = [by_id[fid] for fid in sorted(set(fixture_ids))]
    else:
        selected = sorted(fixtures, key=lambda f: (fixture_key(f), fixture_category(f)))
    if categories:
        known_categories = {fixture_category(fixture) for fixture in fixtures}
        unknown_categories = sorted(set(categories) - known_categories)
        if unknown_categories:
            judge_error(f"unknown fixture category: {unknown_categories[0]}")
        selected = [f for f in selected if fixture_category(f) in set(categories)]
    if not selected:
        judge_error("no fixtures selected by the requested filters")
    return selected


def normalize_candidate_output(raw: Any, fixture: dict, manifest: dict) -> dict:
    if not isinstance(raw, dict):
        raise JudgeFailure(
            f"fixture {fixture_key(fixture)} candidate output is not an object",
            category="candidate_output",
            field="",
            invariant=fixture_invariant(fixture),
            fixture_id=fixture_key(fixture),
            fixture_category=fixture_category(fixture),
            detail=f"candidate output type is {type(raw).__name__}, expected object",
        )
    ctx = corpus_tool.make_ctx(Path("/nonexistent-parity-sandbox"), None, manifest)

    def norm_text(value: str, cursor: bool = False) -> str:
        return corpus_tool.normalize_text(value, ctx, cursor=cursor)

    out: dict[str, Any] = {}
    for key, value in raw.items():
        if key in ("stdout", "stderr") and isinstance(value, str):
            out[key] = norm_text(value)
        elif key == "frame" and isinstance(value, str):
            out[key] = norm_text(value, cursor=True)
        elif key == "files" and isinstance(value, dict):
            files: dict[str, Any] = {}
            for path, content in value.items():
                npath = norm_text(path) if isinstance(path, str) else path
                files[npath] = norm_text(content) if isinstance(content, str) else content
            out[key] = files
        elif key == "wire" and isinstance(value, list):
            wire: list[Any] = []
            for request in value:
                if isinstance(request, dict):
                    req = copy.deepcopy(request)
                    headers = req.get("headers")
                    if isinstance(headers, dict):
                        normalized_headers: dict[str, Any] = {}
                        for name, header_value in headers.items():
                            if str(name).lower() == "authorization":
                                normalized_headers[name] = "<REDACTED>"
                            elif isinstance(header_value, str):
                                normalized_headers[name] = norm_text(header_value)
                            else:
                                normalized_headers[name] = header_value
                        req["headers"] = normalized_headers
                    if isinstance(req.get("path"), str):
                        req["path"] = norm_text(req["path"])
                    if "body" in req:
                        req["body"] = corpus_tool.normalize_value(req["body"], ctx)
                    wire.append(req)
                else:
                    wire.append(copy.deepcopy(request))
            out[key] = wire
        else:
            out[key] = copy.deepcopy(value)
    return out


def run_candidate_live(fixture: dict, candidate: Path, manifest: dict) -> dict:
    fid = fixture_key(fixture)
    spec = corpus_tool.SCENARIO_BY_ID.get(fid)
    if spec is None:
        spec = {
            "id": fid,
            "invariants": list(fixture.get("expected", {}).get("invariants", [])),
            "error_class": fixture.get("expected", {}).get("error_class"),
        }
    else:
        spec = copy.deepcopy(spec)
    candidate_manifest = copy.deepcopy(manifest)
    candidate_manifest["oracle"]["pi_bin"] = str(candidate)
    try:
        output, _, _ = corpus_tool.run_once(spec, fixture["input"], candidate_manifest)
    except SystemExit as exc:
        raise JudgeFailure(
            f"fixture {fid} candidate execution failed (corpus runner exit {exc.code})",
            category="candidate_execution",
            field="",
            invariant=fixture_invariant(fixture),
            fixture_id=fid,
            fixture_category=fixture_category(fixture),
            detail=f"candidate runner exited {exc.code}",
        ) from exc
    except Exception as exc:  # pragma: no cover - defensive conversion
        raise JudgeFailure(
            f"fixture {fid} candidate execution error: {exc}",
            category="candidate_execution",
            field="",
            invariant=fixture_invariant(fixture),
            fixture_id=fid,
            fixture_category=fixture_category(fixture),
            detail=str(exc),
        ) from exc
    return output


def jsonl_lines(text: str) -> list[str] | None:
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) < 2:
        return None
    try:
        for line in lines:
            json.loads(line)
    except json.JSONDecodeError:
        return None
    return lines


def first_text_diff(expected: str, actual: str) -> str:
    limit = min(len(expected), len(actual))
    index = next((i for i in range(limit) if expected[i] != actual[i]), limit)
    if index >= len(actual) and len(actual) < len(expected):
        return f"truncated: expected {len(expected)} chars, got {len(actual)} chars at offset {index}"
    if index >= len(expected) and len(expected) < len(actual):
        return f"extra bytes: expected {len(expected)} chars, got {len(actual)} chars at offset {index}"
    snippet_expected = expected[max(0, index - 40): index + 80]
    snippet_actual = actual[max(0, index - 40): index + 80]
    return (
        f"first difference at char {index}: "
        f"expected {snippet_expected!r}, actual {snippet_actual!r}"
    )


def first_value_diff(expected: Any, actual: Any, path: str = "wire") -> str:
    if type(expected) is not type(actual):
        return f"{path}: type {type(expected).__name__} != {type(actual).__name__}"
    if isinstance(expected, dict):
        keys = sorted(set(expected) | set(actual))
        for key in keys:
            if key not in expected:
                return f"{path}.{key}: unexpected field"
            if key not in actual:
                return f"{path}.{key}: missing field"
            diff = first_value_diff(expected[key], actual[key], f"{path}.{key}")
            if diff:
                return diff
        return ""
    if isinstance(expected, list):
        if len(expected) != len(actual):
            return f"{path}: length {len(expected)} != {len(actual)}"
        for i, (left, right) in enumerate(zip(expected, actual)):
            diff = first_value_diff(left, right, f"{path}[{i}]")
            if diff:
                return diff
        return ""
    if expected != actual:
        if isinstance(expected, str) and isinstance(actual, str):
            return f"{path}: {first_text_diff(expected, actual)}"
        return f"{path}: expected {expected!r}, actual {actual!r}"
    return ""


def make_failure(
    fixture: dict,
    category: str,
    field: str,
    detail: str,
) -> JudgeFailure:
    fid = fixture_key(fixture)
    return JudgeFailure(
        f"fixture {fid} mismatch in {field or 'output'}: {detail}",
        category=category,
        field=field,
        invariant=fixture_invariant(fixture),
        fixture_id=fid,
        fixture_category=fixture_category(fixture),
        detail=detail,
    )


def compare_outputs(fixture: dict, candidate: dict) -> None:
    expected = fixture["expected"]
    extra_fields = sorted(set(candidate) - ALLOWED_OUTPUT_FIELDS)
    if extra_fields:
        raise make_failure(
            fixture,
            "unexpected_output_field",
            extra_fields[0],
            f"unexpected candidate output field {extra_fields[0]!r}",
        )
    for field in FIELD_ORDER:
        if field not in expected:
            continue
        if field not in candidate:
            raise make_failure(fixture, field, field, f"candidate output is missing {field!r}")
        want = expected[field]
        got = candidate[field]
        if field == "exit_code":
            if type(want) is not int or type(got) is not int:
                raise make_failure(fixture, "exit_code", field, f"non-integer exit code: expected {want!r}, actual {got!r}")
            if want != got:
                raise make_failure(fixture, "exit_code", field, f"expected exit code {want}, actual {got}")
        elif field in ("stdout", "stderr", "frame"):
            if not isinstance(want, str) or not isinstance(got, str):
                raise make_failure(fixture, field, field, f"expected string output, got {type(got).__name__}")
            if want != got:
                category = field
                if field == "stdout":
                    want_lines = jsonl_lines(want)
                    got_lines = jsonl_lines(got)
                    if want_lines is not None and got_lines is not None and Counter(want_lines) == Counter(got_lines):
                        category = "event_order"
                elif field == "frame":
                    category = "tui_frame"
                detail = first_text_diff(want, got)
                if field == "frame" and len(got) < len(want):
                    detail = f"truncated frame: {detail}"
                raise make_failure(fixture, category, field, detail)
        elif field == "files":
            if not isinstance(want, dict) or not isinstance(got, dict):
                raise make_failure(fixture, "files", field, f"expected file map, got {type(got).__name__}")
            want_keys = sorted(want)
            got_keys = sorted(got)
            for key in want_keys:
                if key not in got:
                    cat = "session_bytes" if (fixture_category(fixture) == "session" or key.endswith(".jsonl")) else "files"
                    raise make_failure(fixture, cat, f"files[{key}]", f"missing file {key!r}")
            for key in got_keys:
                if key not in want:
                    cat = "session_bytes" if (fixture_category(fixture) == "session" or key.endswith(".jsonl")) else "files"
                    raise make_failure(fixture, cat, f"files[{key}]", f"unexpected file {key!r}")
            for key in want_keys:
                wval, gval = want[key], got[key]
                if not isinstance(wval, str) or not isinstance(gval, str):
                    cat = "session_bytes" if (fixture_category(fixture) == "session" or key.endswith(".jsonl")) else "files"
                    raise make_failure(fixture, cat, f"files[{key}]", f"non-string file content for {key!r}")
                if wval != gval:
                    cat = "session_bytes" if (fixture_category(fixture) == "session" or key.endswith(".jsonl")) else "files"
                    detail = f"file {key!r}: {first_text_diff(wval, gval)}"
                    raise make_failure(fixture, cat, f"files[{key}]", detail)
        elif field == "wire":
            if not isinstance(want, list) or not isinstance(got, list):
                raise make_failure(fixture, "provider_wire", field, f"expected wire list, got {type(got).__name__}")
            if want != got:
                detail = first_value_diff(want, got, "wire")
                raise make_failure(fixture, "provider_wire", field, detail)
        elif field == "error_class":
            if want != got:
                raise make_failure(fixture, "error_class", field, f"expected error_class {want!r}, actual {got!r}")



def format_failure(failure: JudgeFailure) -> str:
    lines = [
        (
            "parity judge FAIL: "
            f"fixture {failure.fixture_id or '<unknown>'} "
            f"fixture_category={failure.fixture_category or '<unknown>'} "
            f"mismatch category={failure.category} "
            f"field={failure.field or '<output>'}"
        ),
        f"detail: {failure.detail}",
        f"invariant: {failure.invariant}",
    ]
    return "\n".join(lines)


def write_report(path: Path | None, report: dict) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def cmd_selftest() -> int:
    selftest = ROOT / "tests" / "parity" / "selftest.py"
    if not selftest.is_file():
        judge_error(f"missing parity judge self-test: {selftest}")
    proc = subprocess.run([sys.executable, str(selftest)])
    return proc.returncode


def run_judge(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest).resolve()
    manifest = corpus_tool.load_manifest(manifest_path)

    if args.fixture_file and (args.fixture or args.category):
        judge_error("--fixture-file cannot be combined with --fixture or --category")
    if args.fixture_file:
        fixtures = []
        for raw_path in args.fixture_file:
            path = Path(raw_path).resolve()
            fixture = load_json_file(path, "fixture")
            if not isinstance(fixture, dict):
                judge_error(f"fixture is not a JSON object: {path}")
            fixtures.append(fixture)
        selected = sorted(fixtures, key=lambda f: fixture_key(f))
    else:
        selected = select_fixtures(load_corpus_fixtures(Path(args.corpus_dir).resolve()), args.fixture, args.category)

    candidate_path: Path | None = None
    candidate_output: dict[str, Any] | None = None
    if args.candidate and args.candidate_output:
        judge_error("specify exactly one of --candidate or --candidate-output")
    if args.candidate:
        candidate_path = Path(args.candidate).resolve()
        if not candidate_path.is_file():
            judge_error(f"missing candidate executable: {candidate_path}")
        if not os.access(candidate_path, os.X_OK):
            judge_error(f"candidate is not executable: {candidate_path}")
    elif args.candidate_output:
        raw_map = load_json_file(Path(args.candidate_output).resolve(), "candidate output map")
        if not isinstance(raw_map, dict):
            judge_error("candidate output map must be a JSON object keyed by fixture id")
        candidate_output = raw_map
    else:
        judge_error("--candidate or --candidate-output is required")

    selected_ids = [fixture_key(f) for f in selected]
    selected_categories = sorted({fixture_category(f) for f in selected})
    report: dict[str, Any] = {
        "schema": 1,
        "result": "fail",
        "candidate": str(candidate_path) if candidate_path else f"offline:{args.candidate_output}",
        "total": len(selected),
        "passed": 0,
        "categories": selected_categories,
        "fixtures": [],
        "failure": None,
    }

    try:
        for fixture in selected:
            validate_fixture(fixture)
            fid = fixture_key(fixture)
            if candidate_path is not None:
                candidate = run_candidate_live(fixture, candidate_path, manifest)
            else:
                assert candidate_output is not None
                if fid not in candidate_output:
                    raise JudgeFailure(
                        f"missing candidate output for fixture {fid}",
                        category="candidate_output",
                        field="",
                        invariant=fixture_invariant(fixture),
                        fixture_id=fid,
                        fixture_category=fixture_category(fixture),
                        detail=f"no entry for fixture id {fid!r} in candidate output map",
                    )
                candidate = normalize_candidate_output(candidate_output[fid], fixture, manifest)
            compare_outputs(fixture, candidate)
            report["passed"] += 1
            report["fixtures"].append(
                {"id": fid, "category": fixture_category(fixture), "status": "pass"}
            )
    except JudgeFailure as failure:
        report["failure"] = {
            "fixture": failure.fixture_id,
            "fixture_category": failure.fixture_category,
            "category": failure.category,
            "field": failure.field,
            "detail": failure.detail,
            "invariant": failure.invariant,
        }
        write_report(Path(args.report).resolve() if args.report else None, report)
        print(format_failure(failure), file=sys.stderr)
        return 2

    report["result"] = "pass"
    write_report(Path(args.report).resolve() if args.report else None, report)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))
        return 0
    if len(selected) == 1:
        fixture = selected[0]
        print(
            f"parity judge PASS: fixture {fixture_key(fixture)} "
            f"category={fixture_category(fixture)} "
            f"normalization=documented invariants={len(fixture['expected'].get('invariants', []))}"
        )
    else:
        print(
            f"parity judge PASS: {report['passed']}/{report['total']} fixtures matched "
            f"(categories: {', '.join(selected_categories)})"
        )
    return 0


def main() -> int:
    argv = sys.argv[1:]
    if argv and argv[0] == "selftest":
        return cmd_selftest()
    if argv and argv[0] in ("judge", "compare", "run"):
        argv = argv[1:]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", help="candidate executable to run through the golden scenarios")
    parser.add_argument("--candidate-output", help="JSON map fixture-id -> candidate output (offline comparison/self-tests)")
    parser.add_argument("--fixture", action="append", default=[], help="fixture id to judge (repeatable)")
    parser.add_argument("--category", action="append", default=[], help="fixture category to judge (repeatable)")
    parser.add_argument("--fixture-file", action="append", default=[], help="standalone fixture JSON file (repeatable)")
    parser.add_argument("--corpus-dir", default=str(CORPUS_DIR), help="corpus directory containing fixtures/")
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="frozen oracle manifest path")
    parser.add_argument("--report", help="write machine-readable judge report JSON path")
    parser.add_argument("--json", action="store_true", help="print machine-readable pass report JSON")
    parser.add_argument("--selftest", action="store_true", help="run planted-failure self-tests")
    args = parser.parse_args(argv)
    if args.selftest:
        if args.candidate or args.candidate_output or args.fixture or args.category or args.fixture_file:
            parser.error("--selftest cannot be combined with fixture or candidate options")
        return cmd_selftest()
    return run_judge(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except JudgeFailure as exc:
        print(format_failure(exc), file=sys.stderr)
        sys.exit(2)
