#!/bin/sh
# Two-tier offline build for the bloodpi Blood workspace.
# dev: unoptimized quick iteration binary; release: optimized release binary.
set -eu

case "$0" in
    */*) script_dir=${0%/*} ;;
    *) script_dir=. ;;
esac
ROOT=$(CDPATH= cd -- "$script_dir/.." && pwd -P)
EXPECTED_ORACLE_TREE_SHA256="a460557d3722a39d8647d89b1501f2afb66449c5b53d54936354ac9718758a73"

usage() {
    printf '%s\n' \
        "usage: scripts/build.sh [dev|release|all] [--mode dev|release|all] [--out PATH]" \
        "Builds build/dev/bloodpi and build/release/bloodpi inside the workspace, offline." \
        "Environment: BLOOD_BIN (default blood-0.0.26), BLOODPI_OUT (same as --out)."
}

MODE=all
OUT=""
if [ -n "${BLOODPI_MODE:-}" ]; then
    MODE=$BLOODPI_MODE
fi
while [ $# -gt 0 ]; do
    case "$1" in
        dev|release|all)
            MODE=$1
            shift
            ;;
        --mode)
            [ $# -ge 2 ] || { printf '%s\n' "build.sh: --mode requires a value" >&2; exit 2; }
            MODE=$2
            shift 2
            ;;
        --mode=*)
            MODE=${1#--mode=}
            shift
            ;;
        --dev)
            MODE=dev
            shift
            ;;
        --release)
            MODE=release
            shift
            ;;
        --all)
            MODE=all
            shift
            ;;
        --out)
            [ $# -ge 2 ] || { printf '%s\n' "build.sh: --out requires a path" >&2; exit 2; }
            OUT=$2
            shift 2
            ;;
        --out=*)
            OUT=${1#--out=}
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            printf 'build.sh: unknown argument: %s\n' "$1" >&2
            exit 2
            ;;
    esac
done
if [ -z "$OUT" ] && [ -n "${BLOODPI_OUT:-}" ]; then
    OUT=$BLOODPI_OUT
fi
case "$MODE" in
    dev|release|all) ;;
    *)
        printf 'build.sh: invalid build mode: %s (expected dev, release or all)\n' "$MODE" >&2
        exit 2
        ;;
esac

BLOOD_BIN=${BLOOD_BIN:-${BLOOD:-blood-0.0.26}}
if ! command -v "$BLOOD_BIN" >/dev/null 2>&1; then
    printf "build.sh: missing offline dependency: blood 0.0.26 (binary '%s' not found)\n" "$BLOOD_BIN" >&2
    exit 2
fi
BLOOD_VERSION=$("$BLOOD_BIN" --version 2>&1) || {
    printf "build.sh: missing offline dependency: blood 0.0.26 (cannot execute '%s': %s)\n" "$BLOOD_BIN" "$BLOOD_VERSION" >&2
    exit 2
}
case "$BLOOD_VERSION" in
    *"blood 0.0.26"*) ;;
    *)
        printf 'build.sh: missing offline dependency: blood 0.0.26 required (found: %s)\n' "$BLOOD_VERSION" >&2
        exit 2
        ;;
esac

canonical_path() {
    _target=$1
    case "$_target" in
        /*) ;;
        *) _target="$ROOT/$_target" ;;
    esac
    if command -v python3 >/dev/null 2>&1; then
        python3 - "$_target" <<'PY'
import os
import sys
print(os.path.realpath(os.path.abspath(sys.argv[1])))
PY
        return 0
    fi
    if command -v realpath >/dev/null 2>&1; then
        realpath -m "$_target"
        return 0
    fi
    case "/$_target/" in
        */../*)
            return 1
            ;;
    esac
    printf '%s\n' "$_target"
}

is_inside_root() {
    case "$1" in
        "$ROOT"|"$ROOT"/*) return 0 ;;
        *) return 1 ;;
    esac
}

oracle_tree_sha256() {
    python3 - "$ROOT" <<'PY'
import hashlib
import sys
from pathlib import Path

base = Path(sys.argv[1]) / "oracle"
digest = hashlib.sha256()
if base.is_dir():
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(base).as_posix()
        if "__pycache__" in rel.split("/") or path.suffix == ".pyc":
            continue
        data = path.read_bytes()
        digest.update(rel.encode("utf-8") + b"\0" + hashlib.sha256(data).digest() + b"\n")
print(digest.hexdigest())
PY
}

reject_output_path() {
    _raw=$1
    _real=$(canonical_path "$_raw") || {
        printf 'build.sh: forbidden output path: forbidden shortcut: cannot resolve %s\n' "$_raw" >&2
        exit 2
    }
    case "$_real" in
        "$ROOT")
            printf 'build.sh: forbidden output path: forbidden shortcut: refusing to write the workspace root (%s)\n' "$_raw" >&2
            exit 2
            ;;
        "$ROOT"/*) ;;
        *)
            printf 'build.sh: forbidden output path outside workspace (forbidden shortcut): %s -> %s\n' "$_raw" "$_real" >&2
            exit 2
            ;;
    esac
    case "$_real" in
        "$ROOT/oracle"|"$ROOT/oracle/"*)
            printf 'build.sh: forbidden shortcut: forbidden output path: output path inside frozen oracle: %s\n' "$_raw" >&2
            exit 2
            ;;
        "$ROOT/.git"|"$ROOT/.git/"*)
            printf 'build.sh: forbidden output path: forbidden shortcut: output path inside .git: %s\n' "$_raw" >&2
            exit 2
            ;;
    esac
    if [ -d "$_real" ]; then
        printf 'build.sh: forbidden output path: forbidden shortcut: output path is a directory: %s\n' "$_raw" >&2
        exit 2
    fi
    printf '%s\n' "$_real"
}

check_internal_dir() {
    _label=$1
    _path=$2
    _real=$(canonical_path "$_path") || {
        printf 'build.sh: forbidden output path: forbidden shortcut: cannot resolve %s\n' "$_label" >&2
        exit 2
    }
    case "$_real" in
        "$ROOT"/*) ;;
        *)
            printf 'build.sh: forbidden output path outside workspace (forbidden shortcut): %s resolves to %s\n' "$_label" "$_real" >&2
            exit 2
            ;;
    esac
    case "$_real" in
        "$ROOT/oracle"|"$ROOT/oracle/"*|"$ROOT/.git"|"$ROOT/.git/"*)
            printf 'build.sh: forbidden shortcut: forbidden output path: %s resolves into protected path %s\n' "$_label" "$_real" >&2
            exit 2
            ;;
    esac
}

check_internal_dir ".blood" "$ROOT/.blood"
check_internal_dir "build" "$ROOT/build"

if [ -n "$OUT" ]; then
    OUT_REAL=$(reject_output_path "$OUT")
    if [ "$MODE" = all ]; then
        printf '%s\n' "build.sh: --out requires a single mode (dev or release)" >&2
        exit 2
    fi
    OUT="$OUT_REAL"
else
    case "$MODE" in
        dev)
            OUT="$ROOT/build/dev/bloodpi"
            ;;
        release)
            OUT="$ROOT/build/release/bloodpi"
            ;;
    esac
fi

if ! ORACLE_HASH=$(oracle_tree_sha256); then
    printf '%s\n' "build.sh: missing offline dependency: python3 required for workspace integrity checks" >&2
    exit 2
fi
if [ "$ORACLE_HASH" != "$EXPECTED_ORACLE_TREE_SHA256" ]; then
    printf 'build.sh: forbidden shortcut: frozen oracle tree differs from expected (expected %s, got %s): %s\n' "$EXPECTED_ORACLE_TREE_SHA256" "$ORACLE_HASH" "$ROOT/oracle" >&2
    exit 2
fi

mkdir -p "$ROOT/.blood/db" "$ROOT/.blood/home" "$ROOT/.blood/tmp" "$ROOT/.blood/logs" || {
    printf '%s\n' "build.sh: cannot create workspace build state under $ROOT/.blood" >&2
    exit 2
}

export BLOOD_DB="$ROOT/.blood/db"
export BLOOD_OBJ_CACHE=off
export BLOOD_OFFLINE=1
export BLOOD_TOOLCHAIN=local
export HOME="$ROOT/.blood/home"
export TMPDIR="$ROOT/.blood/tmp"
unset BLOOD_PKG_CACHE BLOOD_CACHE_DIR XDG_CACHE_HOME || true

write_log_to_stdout() {
    while IFS= read -r _line || [ -n "$_line" ]; do
        printf '%s\n' "$_line"
    done < "$1"
}

write_log_to_stderr() {
    while IFS= read -r _line || [ -n "$_line" ]; do
        printf '%s\n' "$_line" >&2
    done < "$1"
}

build_one() {
    _mode=$1
    _out=$2
    if [ "$_mode" = dev ]; then
        _flag=--dev
    else
        _flag=--release
    fi
    _out_dir=${_out%/*}
    [ -n "$_out_dir" ] || _out_dir=/
    mkdir -p "$_out_dir" || {
        printf 'build.sh: forbidden output path: forbidden shortcut: cannot create parent of %s\n' "$_out" >&2
        exit 2
    }
    rm -f "$_out" || {
        printf 'build.sh: forbidden output path: forbidden shortcut: cannot replace %s\n' "$_out" >&2
        exit 2
    }
    _log="$ROOT/.blood/logs/build-$_mode.log"
    if "$BLOOD_BIN" --db "$BLOOD_DB" --frozen build bloodpi.main "$_flag" -o "$_out" >"$_log" 2>&1; then
        write_log_to_stdout "$_log"
    else
        write_log_to_stderr "$_log"
        _log_text=""
        while IFS= read -r _line || [ -n "$_line" ]; do
            _log_text="$_log_text
$_line"
        done < "$_log"
        case "$_log_text" in
            *network*|*Network*|*download*|*Download*|*fetch*|*Fetch*|*http://*|*https://*|*offline*|*Offline*|*toolchain*|*Toolchain*|*registry*|*Registry*)
                printf 'build.sh: missing offline dependency: %s build requires unavailable network/toolchain input (see %s)\n' "$_mode" "$_log" >&2
                ;;
            *)
                printf 'build.sh: build failed in %s mode (see %s)\n' "$_mode" "$_log" >&2
                ;;
        esac
        exit 2
    fi
    if [ ! -x "$_out" ]; then
        printf 'build.sh: missing expected binary artifact: %s\n' "$_out" >&2
        exit 2
    fi
    _real_out=$(canonical_path "$_out") || {
        printf 'build.sh: forbidden output path: forbidden shortcut: cannot resolve %s\n' "$_out" >&2
        exit 2
    }
    if ! is_inside_root "$_real_out"; then
        printf 'build.sh: forbidden output path outside workspace (forbidden shortcut): artifact escaped workspace: %s -> %s\n' "$_out" "$_real_out" >&2
        exit 2
    fi
    case "$_real_out" in
        "$ROOT/oracle"|"$ROOT/oracle/"*)
            printf 'build.sh: forbidden shortcut: forbidden output path: artifact written inside frozen oracle: %s\n' "$_out" >&2
            exit 2
            ;;
    esac
}

if [ "$MODE" = all ]; then
    build_one dev "$ROOT/build/dev/bloodpi"
    build_one release "$ROOT/build/release/bloodpi"
else
    build_one "$MODE" "$OUT"
fi

if ! ORACLE_AFTER=$(oracle_tree_sha256); then
    printf '%s\n' "build.sh: missing offline dependency: python3 required for workspace integrity checks" >&2
    exit 2
fi
if [ "$ORACLE_AFTER" != "$ORACLE_HASH" ] || [ "$ORACLE_AFTER" != "$EXPECTED_ORACLE_TREE_SHA256" ]; then
    printf 'build.sh: forbidden shortcut: frozen oracle tree modified during build (before %s, after %s)\n' "$ORACLE_HASH" "$ORACLE_AFTER" >&2
    exit 2
fi
