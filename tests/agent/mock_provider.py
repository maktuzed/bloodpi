#!/usr/bin/env python3
"""Loopback TLS mock provider for the task 13 agent-loop scenarios.

Serves every recorded provider response for one scenario in order, records and
normalizes the actual HTTP requests, and writes a wire log. Python stdlib plus
system OpenSSL.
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

DROP_KEYS = {"timestamp", "durationMs", "thinkingLevel", "sections"}


def norm_value(value):
    if isinstance(value, list):
        return [norm_value(item) for item in value]
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if key in DROP_KEYS:
                continue
            out[key] = norm_value(item)
        return out
    return value


def norm_request(hit):
    method = hit["method"]
    path = hit["path"]
    body = hit["body"]
    if isinstance(body, dict):
        body = dict(body)
        for key in ("system", "instructions", "prompt_cache_key"):
            body.pop(key, None)
        if isinstance(body.get("messages"), list):
            body["messages"] = [
                message
                for message in body["messages"]
                if not (isinstance(message, dict) and message.get("role") == "system")
            ]
    return {"method": method, "path": path, "body": norm_value(body)}


def make_cert(workdir):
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
        raise RuntimeError("openssl cert generation failed: " + proc.stderr)
    return cert, key


def read_request(conn):
    data = b""
    conn.settimeout(10.0)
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
        raise RuntimeError("unexpected request line: " + repr(lines[0]))
    method, path = parts[0], parts[1]
    headers = {}
    for line in lines[1:]:
        if ":" not in line:
            raise RuntimeError("malformed request header: " + repr(line))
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
    parsed = None
    if body:
        try:
            parsed = json.loads(body.decode("utf-8"))
        except Exception:
            parsed = body.decode("utf-8", "replace")
    return {"method": method, "path": path, "body": parsed}


def send_chunk(conn, payload):
    head = f"{len(payload):x}\r\n".encode("ascii")
    conn.sendall(head + payload + b"\r\n")


def send_sse_response(conn, response):
    frames = "".join(response.get("frames", []))
    payload = frames.encode("utf-8")
    content_type = response.get("contentType", "text/event-stream")
    conn.sendall(
        (
            "HTTP/1.1 200 OK\r\n"
            f"Content-Type: {content_type}\r\n"
            "Transfer-Encoding: chunked\r\n"
            "Connection: close\r\n"
            "\r\n"
        ).encode("ascii")
    )
    step = 64
    for offset in range(0, len(payload), step):
        send_chunk(conn, payload[offset:offset + step])
    conn.sendall(b"0\r\n\r\n")


def send_error_response(conn, response):
    status = int(response.get("status", 500))
    body = response.get("body", "")
    if not isinstance(body, str):
        body = json.dumps(body, separators=(",", ":"), ensure_ascii=False)
    payload = body.encode("utf-8")
    reasons = {400: "Bad Request", 401: "Unauthorized", 403: "Forbidden", 429: "Too Many Requests", 500: "Internal Server Error", 503: "Service Unavailable"}
    reason = reasons.get(status, "Error")
    content_type = response.get("contentType", "application/json")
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--fixtures", default="tests/agent/fixtures/scenarios.json")
    parser.add_argument("--log", default="")
    args = parser.parse_args()

    with open(args.fixtures, "r", encoding="utf-8") as handle:
        scenes = json.load(handle)
    scene = next((item for item in scenes if item["name"] == args.scenario), None)
    if scene is None:
        sys.stderr.write(f"unknown scenario: {args.scenario}\n")
        return 4

    expected = len(scene.get("responses", []))
    workdir = tempfile.mkdtemp(prefix="bloodpi-agent-")
    listener = None
    result = {"ok": False, "mismatch": "server did not run", "served": 0, "expected": expected, "requests": []}
    exit_code = 0
    try:
        cert, key = make_cert(workdir)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_3
        ctx.load_cert_chain(certfile=cert, keyfile=key)
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", 0))
        listener.listen(max(4, expected))
        listener.settimeout(10.0)
        port = listener.getsockname()[1]
        sys.stdout.write(json.dumps({"port": port, "ca_file": cert}) + "\n")
        sys.stdout.flush()

        for index in range(expected):
            raw_conn, _ = listener.accept()
            conn = ctx.wrap_socket(raw_conn, server_side=True)
            hit = read_request(conn)
            result["requests"].append(norm_request(hit))
            response = scene["responses"][index]
            if int(response.get("status", 200)) >= 400:
                send_error_response(conn, response)
            else:
                send_sse_response(conn, response)
            try:
                conn.unwrap().close()
            except Exception:
                try:
                    conn.close()
                except Exception:
                    pass
            result["served"] = index + 1
        result["ok"] = True
        result["mismatch"] = ""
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
