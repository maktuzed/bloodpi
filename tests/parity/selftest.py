#!/usr/bin/env python3
"""Planted-failure and happy-path self-tests for scripts/parity_judge.py."""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JUDGE = ROOT / "scripts" / "parity_judge.py"
CORPUS = ROOT / "oracle" / "corpus"
FIXTURES = CORPUS / "fixtures"


def run_judge(args: list[str], timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(JUDGE), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def load_fixture(fixture_id: str) -> dict:
    category, name = fixture_id.split("/", 1)
    return json.loads((FIXTURES / category / f"{name}.json").read_text(encoding="utf-8"))


def write_json(path: Path, obj: object) -> Path:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def make_executable(path: Path, body: str) -> Path:
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | 0o111)
    return path


def main() -> int:
    errors: list[str] = []
    checks = 0
    tmp = Path(tempfile.mkdtemp(prefix="parity-selftest-"))
    try:
        fixture_ids = sorted(
            f"{path.parent.name}/{path.stem}" for path in FIXTURES.glob("*/*.json")
        )
        fixtures = {fid: load_fixture(fid) for fid in fixture_ids}
        valid_output = {fid: copy.deepcopy(fixture["expected"]) for fid, fixture in fixtures.items()}
        valid_map_path = write_json(tmp / "valid-output.json", valid_output)

        def record(name: str, condition: bool, detail: str) -> None:
            nonlocal checks
            checks += 1
            if not condition:
                errors.append(f"{name}: {detail}")

        def expect_pass(name: str, args: list[str], needle: str = "") -> subprocess.CompletedProcess:
            proc = run_judge(args)
            record(name, proc.returncode == 0 and "PASS" in proc.stdout, f"rc={proc.returncode} stdout={proc.stdout!r} stderr={proc.stderr!r}")
            if needle:
                record(name + " report", needle in proc.stdout, f"missing {needle!r} in stdout={proc.stdout!r}")
            return proc

        def expect_mismatch(
            name: str,
            fixture_id: str,
            expected_category: str,
            *,
            fixture_mutation=None,
            candidate_mutation=None,
            extra_fixture_checks: tuple[str, ...] = (),
        ) -> None:
            fixture = copy.deepcopy(fixtures[fixture_id])
            candidate = copy.deepcopy(fixture["expected"])
            if fixture_mutation is not None:
                fixture_mutation(fixture)
                fixture_path = write_json(tmp / f"{name.replace(' ', '-')}.fixture.json", fixture)
                args = ["--fixture-file", str(fixture_path)]
                candidate_fid = fixture["id"]
            else:
                args = ["--fixture", fixture_id]
                candidate_fid = fixture_id
            if candidate_mutation is not None:
                candidate_mutation(candidate)
            output_map = write_json(tmp / f"{name.replace(' ', '-')}.output.json", {candidate_fid: candidate})
            args = [*args, "--candidate-output", str(output_map)]
            proc = run_judge(args)
            rid = fixture["id"]
            ok = (
                proc.returncode == 2
                and f"mismatch category={expected_category}" in proc.stderr
                and "invariant:" in proc.stderr
                and rid in proc.stderr
            )
            if not ok:
                errors.append(
                    "forbidden shortcut: planted corruption was not caught: "
                    f"{name}: rc={proc.returncode} stdout={proc.stdout!r} stderr={proc.stderr!r}"
                )
            record(name, ok, f"rc={proc.returncode} stdout={proc.stdout!r} stderr={proc.stderr!r}")
            for needle in extra_fixture_checks:
                record(name + f" detail {needle}", needle in proc.stderr, f"missing {needle!r} in stderr={proc.stderr!r}")

        # Happy path: every valid fixture accepted via offline candidate outputs.
        report_path = tmp / "pass-report.json"
        proc = expect_pass(
            "valid corpus accepted",
            ["--candidate-output", str(valid_map_path), "--report", str(report_path)],
            f"{len(fixture_ids)}/{len(fixture_ids)} fixtures matched",
        )
        if report_path.is_file():
            report = json.loads(report_path.read_text(encoding="utf-8"))
            record(
                "pass tracker report",
                report.get("result") == "pass"
                and report.get("schema") == 1
                and report.get("passed") == len(fixture_ids)
                and report.get("total") == len(fixture_ids)
                and len(report.get("fixtures", [])) == len(fixture_ids),
                f"report={report!r}",
            )
        else:
            record("pass tracker report", False, "missing report file")

        expect_pass(
            "category filter accepted",
            ["--category", "tui", "--category", "session", "--candidate-output", str(valid_map_path)],
            "2/2 fixtures matched",
        )
        proc = expect_pass(
            "single fixture concise pass",
            ["--fixture", "cli/version", "--candidate-output", str(valid_map_path)],
            "fixture cli/version",
        )
        minimal = copy.deepcopy(valid_output["cli/version"])
        minimal.pop("invariants", None)
        minimal_map = write_json(tmp / "minimal-output.json", {"cli/version": minimal})
        expect_pass(
            "candidate output without fixture invariants accepted",
            ["--fixture", "cli/version", "--candidate-output", str(minimal_map)],
            "fixture cli/version",
        )
        partial = copy.deepcopy(minimal)
        partial.pop("stderr", None)
        partial_map = write_json(tmp / "partial-output.json", {"cli/version": partial})
        partial_proc = run_judge(["--fixture", "cli/version", "--candidate-output", str(partial_map)])
        record(
            "missing runtime output field rejected",
            partial_proc.returncode == 2 and "mismatch category=stderr" in partial_proc.stderr,
            f"rc={partial_proc.returncode} stderr={partial_proc.stderr!r}",
        )
        record(
            "single fixture report is concise",
            len([line for line in proc.stdout.splitlines() if line.strip()]) == 1,
            f"stdout={proc.stdout!r}",
        )

        # Documented normalization is applied, but semantic content is not sorted or stripped.
        rpc_candidate = copy.deepcopy(fixtures["rpc/state"]["expected"])
        raw_uuid = "11111111-2222-3333-4444-555555555555"
        rpc_candidate["stdout"] = rpc_candidate["stdout"].replace("<UUID_1>", raw_uuid)
        rpc_map = write_json(tmp / "rpc-normalized-output.json", {"rpc/state": rpc_candidate})
        expect_pass(
            "documented session id normalization accepted",
            ["--fixture", "rpc/state", "--candidate-output", str(rpc_map)],
            "fixture rpc/state",
        )

        # Valid fixture under an unrelated id also works (no fixture-name special case).
        renamed = copy.deepcopy(fixtures["headless/text"])
        renamed["id"] = "planted/valid-renamed"
        renamed_path = write_json(tmp / "renamed.fixture.json", renamed)
        renamed_map = write_json(tmp / "renamed.output.json", {"planted/valid-renamed": copy.deepcopy(fixtures["headless/text"]["expected"])})
        expect_pass(
            "renamed valid fixture accepted",
            ["--fixture-file", str(renamed_path), "--candidate-output", str(renamed_map)],
            "planted/valid-renamed",
        )

        # Live candidate execution through the shared isolated sandbox runner.
        fake_ok = make_executable(tmp / "fake-ok.sh", "#!/bin/sh\nprintf '1.12.0\\n'\nexit 0\n")
        fake_bad_exit = make_executable(tmp / "fake-bad-exit.sh", "#!/bin/sh\nprintf '1.12.0\\n'\nexit 1\n")
        expect_pass(
            "live candidate accepted",
            ["--fixture", "cli/version", "--candidate", str(fake_ok)],
            "fixture cli/version",
        )
        live_bad = run_judge(["--fixture", "cli/version", "--candidate", str(fake_bad_exit)])
        record(
            "live candidate mismatch rejected",
            live_bad.returncode == 2
            and "mismatch category=exit_code" in live_bad.stderr
            and "invariant:" in live_bad.stderr,
            f"rc={live_bad.returncode} stderr={live_bad.stderr!r}",
        )
        missing_bin = run_judge(["--fixture", "cli/version", "--candidate", str(tmp / "missing-candidate")])
        record(
            "missing candidate refused",
            missing_bin.returncode == 2 and str(tmp / "missing-candidate") in missing_bin.stderr,
            f"rc={missing_bin.returncode} stderr={missing_bin.stderr!r}",
        )
        empty_map = write_json(tmp / "empty-output.json", {})
        missing_output = run_judge(["--fixture", "cli/version", "--candidate-output", str(empty_map)])
        record(
            "missing candidate output rejected",
            missing_output.returncode == 2 and "mismatch category=candidate_output" in missing_output.stderr,
            f"rc={missing_output.returncode} stderr={missing_output.stderr!r}",
        )
        unknown_id = run_judge(["--fixture", "nope/missing", "--candidate-output", str(valid_map_path)])
        record(
            "unknown fixture id rejected",
            unknown_id.returncode == 2 and "unknown fixture id" in unknown_id.stderr,
            f"rc={unknown_id.returncode} stderr={unknown_id.stderr!r}",
        )

        # Semantic mismatches must never be hidden by normalization.
        def swap_event_order(candidate: dict) -> None:
            lines = candidate["stdout"].splitlines()
            assert len(lines) >= 3
            lines[1], lines[2] = lines[2], lines[1]
            candidate["stdout"] = "\n".join(lines) + "\n"

        expect_mismatch(
            "event order mismatch",
            "headless/json",
            "event_order",
            candidate_mutation=swap_event_order,
            extra_fixture_checks=("invariant:",),
        )
        expect_mismatch(
            "exit code mismatch",
            "headless/text",
            "exit_code",
            candidate_mutation=lambda f: f.__setitem__("exit_code", f["exit_code"] + 1),
        )

        def tamper_session_bytes(candidate: dict) -> None:
            key = next(iter(candidate["files"]))
            candidate["files"][key] = candidate["files"][key] + '{"type":"planted-corruption"}\n'

        expect_mismatch(
            "session bytes mismatch",
            "session/basic",
            "session_bytes",
            candidate_mutation=tamper_session_bytes,
            extra_fixture_checks=("session_bytes",),
        )

        def truncate_tui_frame(candidate: dict) -> None:
            candidate["frame"] = candidate["frame"][: max(1, len(candidate["frame"]) // 2)]

        expect_mismatch(
            "truncated tui frame",
            "tui/startup",
            "tui_frame",
            candidate_mutation=truncate_tui_frame,
            extra_fixture_checks=("truncated",),
        )

        def alter_wire(candidate: dict) -> None:
            candidate["wire"][0]["path"] = "/v1/wrong"

        expect_mismatch(
            "provider wire mismatch",
            "providers/openai-completions",
            "provider_wire",
            candidate_mutation=alter_wire,
        )

        # Planted bad fixtures: corrupt the fixture golden itself while candidate has the original golden.
        expect_mismatch(
            "planted bad exit fixture",
            "headless/text",
            "exit_code",
            fixture_mutation=lambda f: (
                f.__setitem__("id", "planted/wrong-exit"),
                f["expected"].__setitem__("exit_code", 1),
            ),
        )
        expect_mismatch(
            "planted truncated frame fixture",
            "tui/startup",
            "tui_frame",
            fixture_mutation=lambda f: (
                f.__setitem__("id", "planted/truncated-frame"),
                f["expected"].__setitem__("frame", f["expected"]["frame"][:100]),
            ),
        )

        # Undocumented normalization/over-normalization conditions are rejected up front.
        def add_bad_rule(fixture: dict) -> None:
            fixture["id"] = "planted/over-normalize"
            fixture["normalization"] = list(fixture["normalization"]) + ["sort_events"]

        expect_mismatch(
            "undocumented normalization rule",
            "headless/json",
            "normalization",
            fixture_mutation=add_bad_rule,
            extra_fixture_checks=("sort_events", "forbidden shortcut", "normalization removes only documented non-deterministic fields"),
        )

        # Failure report is tracker/CI readable.
        fail_report_path = tmp / "fail-report.json"
        bad_candidate = copy.deepcopy(valid_output)
        bad_candidate["headless/text"]["exit_code"] = 7
        bad_map = write_json(tmp / "bad-output.json", bad_candidate)
        failing = run_judge(
            ["--fixture", "headless/text", "--candidate-output", str(bad_map), "--report", str(fail_report_path)]
        )
        record(
            "failure report rejected",
            failing.returncode == 2 and fail_report_path.is_file(),
            f"rc={failing.returncode} stderr={failing.stderr!r}",
        )
        if fail_report_path.is_file():
            fail_report = json.loads(fail_report_path.read_text(encoding="utf-8"))
            record(
                "failure tracker report",
                fail_report.get("result") == "fail"
                and fail_report.get("failure", {}).get("category") == "exit_code"
                and fail_report.get("failure", {}).get("fixture") == "headless/text"
                and fail_report.get("failure", {}).get("invariant"),
                f"report={fail_report!r}",
            )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if errors:
        for error in errors:
            print(f"parity selftest error: {error}", file=sys.stderr)
        return 2
    print(f"parity judge selftest OK: {checks} checks (valid fixtures accepted, planted corruptions rejected, normalization limited to documented rules)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:
        print(f"parity selftest error: unexpected failure: {exc}", file=sys.stderr)
        sys.exit(2)
