#!/usr/bin/env python3
"""Local loopback OpenAI-compatible TLS SSE mock provider for the task 08 PoC.

Uses only the Python standard library plus the system OpenSSL CLI for a
throwaway self-signed localhost certificate. Binds 127.0.0.1 on an ephemeral
port, serves one connection, prints one JSON line with the port and CA path,
and exits only after cleaning up its temporary certificate directory.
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


def read_request(conn: ssl.SSLSocket) -> tuple[str, dict[str, str], bytes]:
    data = b""
    conn.settimeout(5.0)
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(4096)
        if not chunk:
            raise RuntimeError("client closed before request headers")
        data += chunk
        if len(data) > 64 * 1024:
            raise RuntimeError("request headers too large")
    head, rest = data.split(b"\r\n\r\n", 1)
    lines = head.decode("utf-8").split("\r\n")
    request_line = lines[0]
    parts = request_line.split(" ")
    if len(parts) != 3 or parts[0] != "POST" or parts[1] != "/v1/chat/completions" or not parts[2].startswith("HTTP/1.1"):
        raise RuntimeError(f"unexpected request line: {request_line!r}")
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
    marker = headers.get("x-poc-marker")
    if not marker:
        raise RuntimeError("missing X-Poc-Marker header")
    if headers.get("accept") != "text/event-stream":
        raise RuntimeError("missing Accept: text/event-stream")
    json.loads(body.decode("utf-8"))
    return marker, headers, body


def send_chunk(conn: ssl.SSLSocket, payload: bytes) -> None:
    head = f"{len(payload):x}\r\n".encode("ascii")
    conn.sendall(head + payload + b"\r\n")


def sse(payload: dict | str) -> bytes:
    if isinstance(payload, str):
        return f"data: {payload}\n\n".encode("utf-8")
    return f"data: {json.dumps(payload, separators=(',', ':'))}\n\n".encode("utf-8")


def complete_events(marker: str) -> list[bytes]:
    base = {"id": "chatcmpl-poc", "object": "chat.completion.chunk", "created": 1, "model": "mock-1"}
    def chunk(delta: dict, finish=None) -> bytes:
        return sse({**base, "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]})
    events = [
        chunk({"role": "assistant", "content": f"{marker}:"}),
        chunk({"content": "Blood"}),
        chunk({"content": " streams"}),
        chunk({"content": " SSE"}),
        chunk({"tool_calls": [{"index": 0, "id": "call_poc_1", "type": "function", "function": {"name": "read", "arguments": ""}}]}),
        chunk({"tool_calls": [{"index": 0, "function": {"arguments": "{\"path\":"}}]}),
        chunk({"tool_calls": [{"index": 0, "function": {"arguments": "\"README.md\"}"}}]}),
        chunk({}, "tool_calls"),
        sse({**base, "choices": [], "usage": {"prompt_tokens": 11, "completion_tokens": 7, "total_tokens": 18}}),
        sse("[DONE]"),
    ]
    return events


def send_response_head(conn: ssl.SSLSocket) -> None:
    conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n")
    time.sleep(0.005)
    conn.sendall(b"\r\n")


def abrupt_close(conn: ssl.SSLSocket) -> None:
    # Detach the raw TCP descriptor and shut it down without a TLS close_notify.
    try:
        fd = conn.detach()
    except Exception:
        return
    try:
        raw = socket.socket(fileno=fd)
        try:
            raw.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        raw.close()
    except Exception:
        try:
            os.close(fd)
        except OSError:
            pass


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", required=True, choices=["complete", "incomplete-sse", "incomplete-tls", "disconnect", "abort"])
    args = parser.parse_args()

    workdir = tempfile.mkdtemp(prefix="bloodpi-poc-")
    listener = None
    try:
        cert, key = make_cert(workdir)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_3
        ctx.load_cert_chain(certfile=cert, keyfile=key)
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(8.0)
        port = listener.getsockname()[1]
        sys.stdout.write(json.dumps({"port": port, "ca_file": cert}) + "\n")
        sys.stdout.flush()

        raw_conn, _ = listener.accept()
        conn = ctx.wrap_socket(raw_conn, server_side=True)
        marker, _, _ = read_request(conn)
        send_response_head(conn)

        if args.scenario == "complete":
            events = complete_events(marker)
            # Split an SSE frame across HTTP chunk boundaries and writes so the
            # client must parse incrementally instead of reading one blob.
            joined = events[0] + events[1] + events[2]
            cut = len(events[0]) + len(events[1]) + 7
            send_chunk(conn, joined[:cut])
            conn.sendall(b"")  # no-op keepalive boundary
            send_chunk(conn, joined[cut:])
            for event in events[3:]:
                send_chunk(conn, event)
            conn.sendall(b"0\r\n\r\n")
            try:
                conn.unwrap().close()
            finally:
                pass
            sys.stdout.write("handled=complete\n")
            sys.stdout.flush()
            return 0

        if args.scenario == "incomplete-sse":
            events = complete_events(marker)
            body = events[0] + b'data: {"choices":[{"delta":{"content":"trunc'
            send_chunk(conn, body)
            conn.sendall(b"0\r\n\r\n")
            try:
                conn.unwrap().close()
            finally:
                pass
            sys.stdout.write("handled=incomplete-sse\n")
            sys.stdout.flush()
            return 0

        if args.scenario == "incomplete-tls":
            events = complete_events(marker)
            send_chunk(conn, events[0])
            # Begin another chunk and TLS output, then cut the TCP connection
            # without close_notify so the TLS stream itself is truncated.
            partial = events[1][:12]
            conn.sendall(f"{len(partial) + 20:x}\r\n".encode("ascii") + partial)
            time.sleep(0.01)
            abrupt_close(conn)
            sys.stdout.write("handled=incomplete-tls\n")
            sys.stdout.flush()
            return 0

        if args.scenario == "disconnect":
            events = complete_events(marker)
            send_chunk(conn, events[0])
            time.sleep(0.05)
            conn.sendall(b"40\r\ndata: {\"partial\":")
            time.sleep(0.01)
            abrupt_close(conn)
            sys.stdout.write("handled=disconnect\n")
            sys.stdout.flush()
            return 0

        if args.scenario == "abort":
            events = complete_events(marker)
            send_chunk(conn, events[0])
            # Wait for the client to abort and close the transport; no further
            # stream data is sent so the client remains mid-response.
            deadline = time.monotonic() + 5.0
            closed = False
            while time.monotonic() < deadline:
                conn.settimeout(0.2)
                try:
                    data = conn.recv(256)
                    if data == b"":
                        closed = True
                        break
                except socket.timeout:
                    continue
                except (ssl.SSLError, OSError):
                    closed = True
                    break
            if closed:
                sys.stdout.write("observed-close\n")
                sys.stdout.flush()
                return 0
            sys.stderr.write("abort not observed before timeout\n")
            sys.stderr.flush()
            return 3

        raise RuntimeError(f"unknown scenario {args.scenario}")
    except Exception as exc:  # pragma: no cover - diagnostic path
        sys.stderr.write(f"mock provider error: {exc}\n")
        sys.stderr.flush()
        return 4
    finally:
        try:
            if listener is not None:
                listener.close()
        except Exception:
            pass
        try:
            shutil.rmtree(workdir, ignore_errors=True)
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
