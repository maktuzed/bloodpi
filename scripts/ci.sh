#!/bin/sh
# Deterministic P0 WAVE-EXIT gate for bloodpi.
# Runs all P0 checks offline and records a machine-readable stage report.
set -eu

case "$0" in
    */*) script_dir=${0%/*} ;;
    *) script_dir=. ;;
esac
ROOT=$(CDPATH= cd -- "$script_dir/.." && pwd -P)
cd "$ROOT"

usage() {
    printf '%s\n' \
        "usage: scripts/ci.sh [--skip CHECK]... [--fixture-skip FIXTURE]..." \
        "Runs the complete P0 WAVE-EXIT gate: scaffold builds, Blood checks, oracle, corpus, judge, bench, contracts, tracker and MVP-0 demo." \
        "Any skipped check, missing fixture or failed check exits 2 and names the missing surface."
}

SKIP_CHECKS=""
SKIP_FIXTURES=""
append_skip() {
    _value=$1
    _current=$2
    if [ -z "$_current" ]; then
        printf '%s' "$_value"
    else
        printf '%s, %s' "$_current" "$_value"
    fi
}

while [ $# -gt 0 ]; do
    case "$1" in
        --skip)
            [ $# -ge 2 ] || { printf '%s\n' "ci.sh: --skip requires a check name" >&2; exit 2; }
            SKIP_CHECKS=$(append_skip "$2" "$SKIP_CHECKS")
            shift 2
            ;;
        --skip=*)
            SKIP_CHECKS=$(append_skip "${1#--skip=}" "$SKIP_CHECKS")
            shift
            ;;
        --fixture-skip)
            [ $# -ge 2 ] || { printf '%s\n' "ci.sh: --fixture-skip requires a fixture id" >&2; exit 2; }
            SKIP_FIXTURES=$(append_skip "$2" "$SKIP_FIXTURES")
            shift 2
            ;;
        --fixture-skip=*)
            SKIP_FIXTURES=$(append_skip "${1#--fixture-skip=}" "$SKIP_FIXTURES")
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            printf 'ci.sh: unknown argument: %s\n' "$1" >&2
            exit 2
            ;;
    esac
done

for key_value in \
    "BLOODPI_CI_SKIP=${BLOODPI_CI_SKIP:-}" \
    "CI_SKIP=${CI_SKIP:-}" \
    "BLOODPI_SKIP=${BLOODPI_SKIP:-}"; do
    _key=${key_value%%=*}
    _value=${key_value#*=}
    if [ -n "$_value" ]; then
        SKIP_CHECKS=$(append_skip "$_value" "$SKIP_CHECKS")
    fi
done
for key_value in \
    "BLOODPI_CI_SKIP_FIXTURE=${BLOODPI_CI_SKIP_FIXTURE:-}" \
    "CI_SKIP_FIXTURE=${CI_SKIP_FIXTURE:-}" \
    "BLOODPI_SKIP_FIXTURE=${BLOODPI_SKIP_FIXTURE:-}"; do
    _key=${key_value%%=*}
    _value=${key_value#*=}
    if [ -n "$_value" ]; then
        SKIP_FIXTURES=$(append_skip "$_value" "$SKIP_FIXTURES")
    fi
done

if [ -n "$SKIP_CHECKS" ]; then
    case "$SKIP_CHECKS" in
        */*) printf 'ci error: skipped required P0 fixture(s): %s\n' "$SKIP_CHECKS" >&2 ;;
        *) printf 'ci error: skipped required P0 check(s): %s\n' "$SKIP_CHECKS" >&2 ;;
    esac
    printf '%s\n' "P0 WAVE-EXIT FAIL: a required P0 check was skipped" >&2
    exit 2
fi
if [ -n "$SKIP_FIXTURES" ]; then
    printf 'ci error: skipped required P0 fixture(s): %s\n' "$SKIP_FIXTURES" >&2
    printf '%s\n' "P0 WAVE-EXIT FAIL: a required P0 fixture was skipped" >&2
    exit 2
fi

# Fail-closed completeness check: every required P0 fixture, artifact and check must exist.
if ! python3 - "$ROOT" <<'PY'
import hashlib
import json
import os
import sys
from pathlib import Path

root = Path(sys.argv[1])
errors: list[str] = []

EXPECTED_CORPUS_ID = "bloodpi-pi-1.12.0-v1"
EXPECTED_CORPUS_REVISION = "bloodpi-corpus-1"
EXPECTED_FIXTURE_COUNT = 16
EXPECTED_BUILD_SH_SHA256 = "ec7b719024227194408d84fc4de7a3250a3b9d59d7bfd24ed931a93b56689e41"
EXPECTED_ORACLE_TREE_SHA256 = "a460557d3722a39d8647d89b1501f2afb66449c5b53d54936354ac9718758a73"
EXPECTED_CATEGORIES = {
    "cli": 2,
    "codemode": 1,
    "extensions": 1,
    "headless": 2,
    "mcp": 1,
    "negative": 3,
    "packages": 1,
    "providers": 1,
    "rpc": 1,
    "session": 1,
    "tools": 1,
    "tui": 1,
}

REQUIRED_FILES = [
    ("gitignore", ".gitignore"),
    ("oracle manifest", "oracle/manifest.json"),
    ("oracle probe", "oracle/probes/basic.json"),
    ("corpus index", "oracle/corpus/index.json"),
    ("bench corpus", "bench/corpus.json"),
    ("bench baseline", "bench/baseline.json"),
    ("bench session", "bench/session.jsonl"),
    ("bench probe", "bench/probes.py"),
    ("bench selftest", "bench/tests/selftest.py"),
    ("contract lock", "docs/contracts/reference/contracts.lock.json"),
    ("contract sources", "docs/contracts/reference/sources.json"),
    ("contract surface", "docs/contracts/reference/surface.json"),
    ("contract cli-help", "docs/contracts/reference/cli-help.txt"),
    ("build script", "scripts/build.sh"),
    ("ci script", "scripts/ci.sh"),
    ("oracle script", "scripts/record_oracle.sh"),
    ("corpus script", "scripts/record_corpus.sh"),
    ("judge script", "scripts/parity_judge.py"),
    ("bench script", "scripts/bench_gate.py"),
    ("todo script", "scripts/todo.py"),
    ("Makefile", "Makefile"),
    ("flake", "flake.nix"),
    ("README", "README.md"),
    ("package manifest", "package.blood"),
    ("scaffold source", "src/main.blood"),
    ("oracle tests", "oracle/tests/test_oracle.py"),
    ("corpus tests", "oracle/corpus/tests/test_corpus.py"),
    ("judge selftest", "tests/parity/selftest.py"),
    ("judge tests", "tests/parity/test_parity_judge.py"),
    ("contract tests", "docs/contracts/tests/test_contracts.py"),
]

for label, rel in REQUIRED_FILES:
    if not (root / rel).is_file():
        errors.append(f"missing required P0 {label}: {rel}")

build_script_path = root / "scripts/build.sh"
if build_script_path.is_file():
    actual_build_hash = hashlib.sha256(build_script_path.read_bytes()).hexdigest()
    if actual_build_hash != EXPECTED_BUILD_SH_SHA256:
        errors.append(
            f"forbidden shortcut: scripts/build.sh differs from frozen P0 build script "
            f"(expected {EXPECTED_BUILD_SH_SHA256}, got {actual_build_hash})"
        )

oracle_tree = root / "oracle"
oracle_tree_digest = hashlib.sha256()
if oracle_tree.is_dir():
    for oracle_path in sorted(oracle_tree.rglob("*")):
        if not oracle_path.is_file():
            continue
        rel_oracle = oracle_path.relative_to(oracle_tree).as_posix()
        if "__pycache__" in rel_oracle.split("/") or oracle_path.suffix == ".pyc":
            continue
        oracle_data = oracle_path.read_bytes()
        oracle_tree_digest.update(rel_oracle.encode("utf-8") + b"\0" + hashlib.sha256(oracle_data).digest() + b"\n")
actual_oracle_tree_hash = oracle_tree_digest.hexdigest()
if actual_oracle_tree_hash != EXPECTED_ORACLE_TREE_SHA256:
    errors.append(
        f"forbidden shortcut: frozen oracle tree differs from expected "
        f"(expected {EXPECTED_ORACLE_TREE_SHA256}, got {actual_oracle_tree_hash})"
    )

manifest_path = root / "oracle/manifest.json"
if manifest_path.is_file():
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"invalid oracle manifest: {exc}")
        manifest = {}
    if manifest:
        pi_bin = Path(str((manifest.get("oracle") or {}).get("pi_bin", "")))
        if not pi_bin.is_file():
            errors.append(f"missing P0 reference pi binary: {pi_bin}")
        elif not os.access(pi_bin, os.X_OK):
            errors.append(f"P0 reference pi binary is not executable: {pi_bin}")
        corpus_meta = manifest.get("corpus") or {}
        if corpus_meta.get("revision") != EXPECTED_CORPUS_REVISION:
            errors.append(f"corpus revision drift: manifest has {corpus_meta.get('revision')!r}, expected {EXPECTED_CORPUS_REVISION!r}")
        if corpus_meta.get("fixture_count") != EXPECTED_FIXTURE_COUNT:
            errors.append(f"partial P0 corpus: manifest fixture_count={corpus_meta.get('fixture_count')!r}, expected {EXPECTED_FIXTURE_COUNT}")
        if corpus_meta.get("categories") != EXPECTED_CATEGORIES:
            errors.append("partial P0 corpus: manifest categories differ from the frozen P0 requirements")
        index_meta_path = root / str(corpus_meta.get("index", ""))
        if not index_meta_path.is_file():
            errors.append(f"missing P0 corpus index: {corpus_meta.get('index')!r}")
        else:
            expected_index_hash = corpus_meta.get("index_sha256")
            if expected_index_hash:
                actual_index_hash = hashlib.sha256(index_meta_path.read_bytes()).hexdigest()
                if actual_index_hash != expected_index_hash:
                    errors.append(f"forbidden shortcut: corpus index checksum drift: {corpus_meta.get('index')} (manifest expects {expected_index_hash})")

index_path = root / "oracle/corpus/index.json"
if index_path.is_file():
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"invalid corpus index: {exc}")
        index = {}
    if index:
        fixtures = index.get("fixtures") or []
        if index.get("corpus_id") != EXPECTED_CORPUS_ID:
            errors.append(f"corpus id drift: {index.get('corpus_id')!r}")
        if index.get("revision") != EXPECTED_CORPUS_REVISION:
            errors.append(f"corpus revision drift: {index.get('revision')!r}")
        if index.get("fixture_count") != EXPECTED_FIXTURE_COUNT or len(fixtures) != EXPECTED_FIXTURE_COUNT:
            errors.append(
                f"partial P0 corpus: index has fixture_count={index.get('fixture_count')!r} and {len(fixtures)} entries, expected {EXPECTED_FIXTURE_COUNT}"
            )
        if index.get("categories") != EXPECTED_CATEGORIES:
            errors.append("partial P0 corpus: index categories differ from the frozen P0 requirements")
        seen_ids: set[str] = set()
        for fixture in fixtures:
            fixture_id = str(fixture.get("id", "<missing-id>"))
            if fixture_id in seen_ids:
                errors.append(f"duplicate P0 fixture: {fixture_id}")
            seen_ids.add(fixture_id)
            rel_in_index = str(fixture.get("path", ""))
            rel = f"oracle/corpus/{rel_in_index}"
            path = root / rel
            if not path.is_file():
                errors.append(f"missing P0 fixture: {fixture_id} ({rel})")
                continue
            expected_hash = fixture.get("sha256")
            if expected_hash:
                actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
                if actual_hash != expected_hash:
                    errors.append(f"forbidden shortcut: corrupt P0 fixture: {fixture_id} ({rel}) checksum {actual_hash} != {expected_hash}")
        expected_ids = {
            "cli/help", "cli/version", "codemode/basic", "extensions/tool",
            "headless/json", "headless/text", "mcp/list-empty", "negative/session-id-conflict",
            "negative/unknown-flag", "negative/unknown-provider", "packages/local-install",
            "providers/openai-completions", "rpc/state", "session/basic", "tools/flow", "tui/startup",
        }
        missing_ids = sorted(expected_ids - seen_ids)
        if missing_ids:
            errors.append("partial P0 corpus: missing fixture ids: " + ", ".join(missing_ids))

if errors:
    for error in errors:
        print(f"ci error: {error}", file=sys.stderr)
    if any("forbidden shortcut" in error for error in errors):
        print("P0 WAVE-EXIT FAIL: forbidden shortcut detected", file=sys.stderr)
    else:
        print("P0 WAVE-EXIT FAIL: partial P0 corpus or missing required artifact/check", file=sys.stderr)
    raise SystemExit(2)
print(f"P0 completeness OK: {EXPECTED_FIXTURE_COUNT} fixtures across {len(EXPECTED_CATEGORIES)} categories verified; required checks present")
PY
then
    exit 2
fi

mkdir -p "$ROOT/.blood/logs" "$ROOT/.blood/db" "$ROOT/.blood/home" "$ROOT/.blood/tmp" "$ROOT/build/p0"
RESULTS="$ROOT/.blood/logs/p0-results.tsv"
REPORT="$ROOT/build/p0/ci-report.json"
: > "$RESULTS"
CHECKS_OK=0

BLOOD_BIN=${BLOOD_BIN:-blood-0.0.25}
REF_PI=$(python3 - "$ROOT/oracle/manifest.json" <<'PY'
import json
import sys
print(json.load(open(sys.argv[1], encoding="utf-8"))["oracle"]["pi_bin"])
PY
)

blood_cmd() {
    (
        unset BLOOD_PKG_CACHE BLOOD_CACHE_DIR XDG_CACHE_HOME || true
        export BLOOD_DB="$ROOT/.blood/db"
        export BLOOD_OBJ_CACHE=off
        export BLOOD_OFFLINE=1
        export BLOOD_TOOLCHAIN=local
        export HOME="$ROOT/.blood/home"
        export TMPDIR="$ROOT/.blood/tmp"
        exec "$BLOOD_BIN" --db "$ROOT/.blood/db" --frozen "$@"
    )
}

run_demo() {
    _dev=$("$ROOT/build/dev/bloodpi" --version) || return 1
    _rel=$("$ROOT/build/release/bloodpi" --version) || return 1
    [ "$_dev" = "bloodpi 0.0.0-p0" ] || return 1
    [ "$_rel" = "bloodpi 0.0.0-p0" ] || return 1
    "$ROOT/build/release/bloodpi" --help >/dev/null || return 1
    printf 'mvp0 demo: dev=%s release=%s\n' "$_dev" "$_rel"
}

write_report() {
    _status=$1
    _failed=$2
    _detail=${3:-}
    python3 - "$ROOT" "$RESULTS" "$REPORT" "$_status" "$_failed" "$_detail" <<'PY'
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
results_path = Path(sys.argv[2])
report_path = Path(sys.argv[3])
status = sys.argv[4]
failed = sys.argv[5]
detail = sys.argv[6]
checks = []
if results_path.is_file():
    for line in results_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) >= 2:
            checks.append({"name": parts[0], "status": parts[1]})
index = json.loads((root / "oracle/corpus/index.json").read_text(encoding="utf-8"))
report = {
    "schema": 1,
    "stage": "P0",
    "result": status,
    "fixtures": index.get("fixture_count", 0),
    "categories": index.get("categories", {}),
    "checks": checks,
    "failed_check": failed or None,
    "detail": detail or None,
    "mvp0_demo": "bloodpi 0.0.0-p0" if any(c["name"] == "mvp0-demo" and c["status"] == "pass" for c in checks) else None,
}
report_path.parent.mkdir(parents=True, exist_ok=True)
report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
PY
}

run_check() {
    _name=$1
    shift
    _log="$ROOT/.blood/logs/check-$_name.log"
    printf 'P0 check: %-18s ... ' "$_name"
    if "$@" >"$_log" 2>&1; then
        printf 'OK\n'
        printf '%s\tpass\n' "$_name" >> "$RESULTS"
        CHECKS_OK=$((CHECKS_OK + 1))
    else
        printf 'FAIL\n'
        printf '%s\tfail\n' "$_name" >> "$RESULTS"
        _saw_shortcut=0
        while IFS= read -r _line || [ -n "$_line" ]; do
            printf '  %s\n' "$_line" >&2
            case "$_line" in
                *"forbidden shortcut"*) _saw_shortcut=1 ;;
            esac
        done < "$_log"
        printf 'P0 WAVE-EXIT FAIL: check failed: %s\n' "$_name" >&2
        if [ "$_saw_shortcut" = 1 ]; then
            printf 'P0 WAVE-EXIT FAIL: forbidden shortcut detected: %s\n' "$_name" >&2
        fi
        write_report fail "$_name" "check failed: $_name"
        printf 'P0 report: %s\n' "$REPORT" >&2
        exit 2
    fi
}

run_check build-dev "$ROOT/scripts/build.sh" dev
run_check build-release "$ROOT/scripts/build.sh" release
run_check blood-check blood_cmd check
run_check blood-lint blood_cmd lint
run_check blood-test blood_cmd test
run_check mvp0-demo run_demo
run_check oracle-verify "$ROOT/scripts/record_oracle.sh" verify
run_check oracle-selftest "$ROOT/scripts/record_oracle.sh" selftest
run_check corpus-verify "$ROOT/scripts/record_corpus.sh" verify
run_check judge-selftest python3 "$ROOT/scripts/parity_judge.py" selftest
run_check judge-reference python3 "$ROOT/scripts/parity_judge.py" --candidate "$REF_PI"
run_check bench-validate python3 "$ROOT/scripts/bench_gate.py" validate
run_check bench-selftest python3 "$ROOT/scripts/bench_gate.py" selftest
run_check contracts-check python3 "$ROOT/docs/contracts/check_contracts.py"
run_check contracts-review python3 "$ROOT/docs/contracts/review_contracts.py"
run_check contracts-tests python3 -m unittest discover -s "$ROOT/docs/contracts/tests" -p 'test_*.py'
run_check parity-tests python3 -m unittest discover -s "$ROOT/tests/parity" -p 'test_*.py'
run_check todo-validate python3 "$ROOT/scripts/todo.py" --root "$ROOT" validate

verify_pinned_integrity() {
    python3 - "$ROOT" <<'PY'
import hashlib
import sys
from pathlib import Path

root = Path(sys.argv[1])
EXPECTED_BUILD_SH_SHA256 = "ec7b719024227194408d84fc4de7a3250a3b9d59d7bfd24ed931a93b56689e41"
EXPECTED_ORACLE_TREE_SHA256 = "a460557d3722a39d8647d89b1501f2afb66449c5b53d54936354ac9718758a73"
errors: list[str] = []

build_script = root / "scripts/build.sh"
if not build_script.is_file():
    errors.append("scripts/build.sh is missing after P0 checks")
else:
    actual_build_hash = hashlib.sha256(build_script.read_bytes()).hexdigest()
    if actual_build_hash != EXPECTED_BUILD_SH_SHA256:
        errors.append(
            f"scripts/build.sh changed during P0 checks (expected {EXPECTED_BUILD_SH_SHA256}, got {actual_build_hash})"
        )

oracle_base = root / "oracle"
oracle_digest = hashlib.sha256()
if oracle_base.is_dir():
    for path in sorted(oracle_base.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(oracle_base).as_posix()
        if "__pycache__" in rel.split("/") or path.suffix == ".pyc":
            continue
        data = path.read_bytes()
        oracle_digest.update(rel.encode("utf-8") + b"\0" + hashlib.sha256(data).digest() + b"\n")
actual_oracle_hash = oracle_digest.hexdigest()
if actual_oracle_hash != EXPECTED_ORACLE_TREE_SHA256:
    errors.append(
        f"frozen oracle tree changed during P0 checks (expected {EXPECTED_ORACLE_TREE_SHA256}, got {actual_oracle_hash})"
    )

if errors:
    for error in errors:
        print(f"ci error: forbidden shortcut: {error}", file=sys.stderr)
    print("P0 WAVE-EXIT FAIL: forbidden shortcut detected", file=sys.stderr)
    raise SystemExit(2)
print("P0 integrity OK: frozen oracle tree and build script unchanged")
PY
}

if ! verify_pinned_integrity; then
    printf 'integrity\tfail\n' >> "$RESULTS"
    write_report fail "integrity" "forbidden shortcut: frozen oracle or build script modified during P0 checks"
    printf 'P0 report: %s\n' "$REPORT" >&2
    exit 2
fi

write_report pass "" ""
printf 'P0 WAVE-EXIT PASS: %s checks passed, 16 fixtures across 12 categories, MVP-0 demo bloodpi 0.0.0-p0\n' "$CHECKS_OK"
python3 - "$REPORT" <<'PY'
import json
import sys
print(json.dumps(json.load(open(sys.argv[1], encoding="utf-8")), sort_keys=True, separators=(",", ":"), ensure_ascii=False))
PY
exit 0
