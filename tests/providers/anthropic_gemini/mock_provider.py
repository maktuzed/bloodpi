#!/usr/bin/env python3
"""Loopback TLS mock provider for the task 12 Anthropic and Gemini transport scenarios.

Reads one recorded scenario from fixtures/scenarios.json, validates the actual
HTTP request against golden/<name>.json request, replays the recorded HTTP/SSE
response (optionally replacing __MOCK_MARKER__), and exits 0 only when the
request matches and the response was delivered. Python stdlib + system OpenSSL.
"""
import argparse
import json
import os
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import time

SELECTED_HEADERS = [
    "accept",
    "anthropic-beta",
    "anthropic-dangerous-direct-browser-access",
    "anthropic-version",
    "content-type",
    "x-api-key",
    "x-fixture-trace",
    "x-goog-api-key",
]


def make_cert(workdir: str) -> tuple[str, str]:
    cert = os.path.join(workdir, "server.pem")
    key = os.path.join(workdir, "server.key")
    proc = subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", key, "-out", cert, "-days", "36500",
            "-subj", "/CN=localhost",
            "-addext", "subjectAltName=DNS:localhost",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"openssl cert generation failed: {proc.stderr}")
    return cert, key


def read_request(conn: ssl.SSLSocket) -> dict:
    data = b""
    conn.settimeout(8.0)
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(4096)
        if not chunk:
            raise RuntimeError("client closed before request headers")
        data += chunk
        if len(data) > 128 * 1024:
            raise RuntimeError("request headers too large")
    head, rest = data.split(b"\r\n\r\n", 1)
    lines = head.decode("utf-8").split("\r\n")
    parts = lines[0].split(" ")
    if len(parts) != 3 or not parts[2].startswith("HTTP/1.1"):
        raise RuntimeError(f"unexpected request line: {lines[0]!r}")
    method, path = parts[0], parts[1]
    headers: dict[str, str] = {}
    for line in lines[1:]:
        if ":" not in line:
            raise RuntimeError(f"malformed request header: {line!r}")
        name, value = line.split(":", 1)
        headers[name.strip().lower()] = value.strip()
    length = int(headers.get("content-length", "0"))
    body = rest
    while len(body) < length:
        chunk = conn.recv(4096)
        if not chunk:
            raise RuntimeError("client closed before request body")
        body += chunk
    body = body[:length]
    parsed_body = None
    if body:
        try:
            parsed_body = json.loads(body.decode("utf-8"))
        except Exception:
            parsed_body = body.decode("utf-8", "replace")
    picked = {name: headers[name] for name in SELECTED_HEADERS if name in headers}
    return {"method": method, "path": path, "headers": picked, "body": parsed_body}


def send_chunk(conn: ssl.SSLSocket, payload: bytes) -> None:
    head = f"{len(payload):x}\r\n".encode("ascii")
    conn.sendall(head + payload + b"\r\n")


def send_sse_response(conn: ssl.SSLSocket, http: dict, marker: str) -> None:
    frames = "".join(http.get("frames", []))
    if marker:
        frames = frames.replace("__MOCK_MARKER__", marker)
    payload = frames.encode("utf-8")
    content_type = http.get("contentType", "text/event-stream")
    conn.sendall(
        (
            "HTTP/1.1 200 OK\r\n"
            f"Content-Type: {content_type}\r\n"
            "Transfer-Encoding: chunked\r\n"
            "Connection: close\r\n"
            "\r\n"
        ).encode("ascii")
    )
    time.sleep(0.002)
    step = 29
    for offset in range(0, len(payload), step):
        send_chunk(conn, payload[offset:offset + step])
    conn.sendall(b"0\r\n\r\n")


def send_error_response(conn: ssl.SSLSocket, http: dict) -> None:
    status = int(http["status"])
    body = http.get("body", "")
    if not isinstance(body, str):
        body = json.dumps(body, separators=(",", ":"), ensure_ascii=False)
    payload = body.encode("utf-8")
    reasons = {401: "Unauthorized", 403: "Forbidden", 429: "Too Many Requests", 500: "Internal Server Error"}
    reason = reasons.get(status, "Error")
    content_type = http.get("contentType", "application/json")
    conn.sendall(
        (
            f"HTTP/1.1 {status} {reason}\r\n"
            f"Content-Type: {content_type}\r\n"
            f"Content-Length: {len(payload)}\r\n"
            "Connection: close\r\n"
            "\r\n"
        ).encode("ascii")
        + payload
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--fixtures", default="tests/providers/anthropic_gemini/fixtures/scenarios.json")
    parser.add_argument("--golden-dir", default="tests/providers/anthropic_gemini/golden")
    parser.add_argument("--log", default="")
    parser.add_argument("--marker", default="")
    args = parser.parse_args()

    with open(args.fixtures, "r", encoding="utf-8") as handle:
        scenes = json.load(handle)
    scene = next((item for item in scenes if item["name"] == args.scenario), None)
    if scene is None:
        sys.stderr.write(f"unknown scenario: {args.scenario}\n")
        return 4
    with open(os.path.join(args.golden_dir, args.scenario + ".json"), "r", encoding="utf-8") as handle:
        expected = json.load(handle)["request"]

    workdir = tempfile.mkdtemp(prefix="bloodpi-anthgem-")
    listener = None
    result = {"ok": False, "mismatch": "server did not run", "actual": None}
    exit_code = 0
    try:
        cert, key = make_cert(workdir)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_3
        ctx.load_cert_chain(certfile=cert, keyfile=key)
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(10.0)
        port = listener.getsockname()[1]
        sys.stdout.write(json.dumps({"port": port, "ca_file": cert}) + "\n")
        sys.stdout.flush()

        raw_conn, _ = listener.accept()
        conn = ctx.wrap_socket(raw_conn, server_side=True)
        actual = read_request(conn)
        result["actual"] = actual
        mismatches = []
        if actual["method"] != expected["method"]:
            mismatches.append(f"method {actual['method']!r} != {expected['method']!r}")
        if actual["path"] != expected["path"]:
            mismatches.append(f"path {actual['path']!r} != {expected['path']!r}")
        if actual["headers"] != expected["headers"]:
            mismatches.append(f"headers {actual['headers']!r} != {expected['headers']!r}")
        if actual["body"] != expected["body"]:
            mismatches.append("body differs")
        if mismatches:
            result["mismatch"] = "; ".join(mismatches)
            exit_code = 2
        else:
            result["ok"] = True
            result["mismatch"] = ""

        http = scene["http"]
        if int(http.get("status", 200)) >= 400:
            send_error_response(conn, http)
        else:
            send_sse_response(conn, http, args.marker)
        try:
            conn.unwrap().close()
        except Exception:
            try:
                conn.close()
            except Exception:
                pass
        sys.stdout.write(f"handled={args.scenario}\n")
        sys.stdout.flush()
    except Exception as exc:
        result["mismatch"] = f"mock provider error: {exc}"
        exit_code = 4
        sys.stderr.write(result["mismatch"] + "\n")
        sys.stderr.flush()
    finally:
        if args.log:
            try:
                with open(args.log, "w", encoding="utf-8") as handle:
                    json.dump(result, handle, indent=2, ensure_ascii=False)
                    handle.write("\n")
            except Exception:
                pass
        try:
            if listener is not None:
                listener.close()
        except Exception:
            pass
        shutil.rmtree(workdir, ignore_errors=True)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
