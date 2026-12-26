"""Offline functional checks for the desktop sidecars. Only use loopback endpoints."""

import base64
import concurrent.futures
import contextlib
import http.client
import http.server
import json
import os
import secrets
import socket
import socketserver
import struct
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path

HOST = "127.0.0.1"
DATA = bytes(range(256)) * 1024
SECRET = secrets.token_hex(16)


class Origin(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", str(len(DATA)))
        self.end_headers()
        self.wfile.write(DATA)

    def log_message(self, *args):
        pass


class Echo(socketserver.BaseRequestHandler):
    def handle(self):
        payload, sock = self.request
        sock.sendto(payload, self.client_address)


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 64


@contextlib.contextmanager
def serve(server):
    with server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.server_address[1]
        finally:
            server.shutdown()
            thread.join()


def ports(n):
    with contextlib.ExitStack() as stack:
        result = []
        for _ in range(n):
            tcp = stack.enter_context(socket.socket())
            tcp.bind((HOST, 0))
            udp = stack.enter_context(socket.socket(type=socket.SOCK_DGRAM))
            udp.bind(tcp.getsockname())
            result.append(tcp.getsockname()[1])
        return result


def recv(s, n):
    data = b""
    while len(data) < n:
        part = s.recv(n - len(data))
        if not part:
            raise EOFError(f"short read after {len(data)} bytes")
        data += part
    return data


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def api(address, route, method="GET", payload=None, status=200, auth=True):
    conn = http.client.HTTPConnection(HOST, address if isinstance(address, int) else 80, timeout=6)
    with contextlib.closing(conn):
        if isinstance(address, Path):
            conn.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            conn.sock.settimeout(6)
            conn.sock.connect(str(address))
        headers = {"Content-Type": "application/json"}
        if auth:
            headers["Authorization"] = "Bearer " + SECRET
        conn.request(method, route, None if payload is None else json.dumps(payload), headers)
        response = conn.getresponse()
        check(response.status == status, f"{route}: HTTP {response.status} != {status}")
        if status == 200:
            return json.loads(
                response.readline() if route in ("/traffic", "/memory") else response.read()
            )


def websocket_sample(ipc, route):
    key = base64.b64encode(os.urandom(16)).decode()
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(6)
        sock.connect(str(ipc))
        request = (
            f"GET {route} HTTP/1.1\r\nHost: localhost\r\nUpgrade: websocket\r\n"
            f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
        )
        sock.sendall(request.encode())
        with sock.makefile("rb") as stream:
            check(stream.readline().startswith(b"HTTP/1.1 101 "), "WebSocket handshake")
            while True:
                line = stream.readline()
                check(line, "incomplete WebSocket headers")
                if line == b"\r\n":
                    break
            opcode, length = stream.read(2)
            check(opcode == 0x81 and length < 128, "expected unmasked WebSocket text")
            check(length != 127, "oversized sample")
            if length == 126:
                length = int.from_bytes(stream.read(2), "big")
            return json.loads(stream.read(length))


def proxy(port, origin, *, tunnel=False, reject=False):
    with contextlib.closing(http.client.HTTPConnection(HOST, port, timeout=8)) as conn:
        if tunnel:
            conn.set_tunnel(HOST, origin)
        url = "/" if tunnel else f"http://{HOST}:{origin}/"
        try:
            conn.request("GET", url)
            response = conn.getresponse()
            ok = response.status == 200 and response.read() == DATA
        except (http.client.RemoteDisconnected, ConnectionResetError):
            if not reject:
                raise
            return
        check(ok != reject, f"proxy {port} reject={reject}, HTTP {response.status}")


def socks(sock, command, port):
    sock.sendall(b"\x05\x01\x00")
    check(recv(sock, 2) == b"\x05\x00", "SOCKS handshake")
    host = HOST if command == 1 else "0.0.0.0"
    sock.sendall(bytes([5, command, 0, 1]) + socket.inet_aton(host) + struct.pack("!H", port))
    reply = recv(sock, 4)
    check(reply[:2] == b"\x05\x00", f"SOCKS command {command}: {reply!r}")
    recv(sock, {1: 4, 4: 16}[reply[3]])
    return struct.unpack("!H", recv(sock, 2))[0]


def dns_test(port, tcp):
    query = struct.pack("!6H", 1234, 256, 1, 0, 0, 0) + b"\x05local\x04test\0\0\1\0\1"
    with socket.socket(type=socket.SOCK_STREAM if tcp else socket.SOCK_DGRAM) as s:
        s.settimeout(4)
        s.connect((HOST, port))
        if tcp:
            s.sendall(struct.pack("!H", len(query)) + query)
            data = recv(s, struct.unpack("!H", recv(s, 2))[0])
        else:
            s.send(query)
            data = s.recv(4096)
        ident, flags, _, count = struct.unpack("!4H", data[:8])
        check(
            ident == 1234 and flags & 15 == 0 and count and socket.inet_aton("192.0.2.15") in data,
            f"DNS answer tcp={tcp}: {data!r}",
        )


@contextlib.contextmanager
def running(cmd, ctl, ipc, logfile, mixed, origin):
    with logfile.open("a") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
        try:
            # Listeners can be up while the tunnel is still loading providers.
            start = time.monotonic()
            failed_probes = 0
            for _ in range(150):
                check(proc.poll() is None, "core stopped during startup")
                try:
                    if (
                        ipc.exists()
                        and api(ctl, "/version")["meta"]
                        and api(ctl, "/configs")["mixed-port"]
                    ):
                        try:
                            proxy(mixed, origin)
                        except (OSError, RuntimeError) as error:
                            failed_probes += 1
                            if failed_probes == 1:
                                print(f"::notice::First preflight failed during startup: {error}")
                        else:
                            print(
                                f"::notice::Ready after {time.monotonic() - start:.3f}s, failed probes={failed_probes}"
                            )
                            break
                except OSError:
                    pass
                time.sleep(0.1)
            else:
                raise TimeoutError("core not ready")
            yield
            check(proc.poll() is None, "core crashed")
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(6)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    raise
        check(proc.returncode == 0, f"exit status {proc.returncode}")


def exercise(exe, root, origin, echo):
    ctl, mixed, http, socksport, dns = ports(5)
    ipc = root / "ctl.sock"
    conf = root / "config.yaml"
    config = {
        "external-controller": f"{HOST}:{ctl}",
        "secret": SECRET,
        "allow-lan": False,
        "port": http,
        "mixed-port": mixed,
        "socks-port": socksport,
        "mode": "rule",
        "hosts": {"local.test": "192.0.2.15"},
        "dns": {
            "enable": True,
            "listen": f"{HOST}:{dns}",
            "use-hosts": True,
            "nameserver": ["127.0.0.1:1"],
        },
        "proxy-groups": [{"name": "Test", "type": "select", "proxies": ["DIRECT", "REJECT"]}],
        "rules": ["MATCH,Test"],
    }
    version = subprocess.check_output([exe, "-v"], text=True, timeout=10)
    check("Traffic Monitor Core 1.0.0" in version and "with_gvisor" in version, version)
    print(version.strip(), flush=True)
    cmd = [exe, "-d", str(root), "-f", str(conf), "-ext-ctl-unix", str(ipc)]
    for sample, valid in [
        ({"rules": ["BADRULE,no-such-proxy"]}, False),
        (dict(config, tun={"enable": True, "stack": "gvisor", "auto-route": False}), True),
        (config, True),
    ]:
        conf.write_text(json.dumps(sample))
        result = subprocess.run(cmd + ["-t"], check=False, capture_output=True, text=True, timeout=15)
        check((result.returncode == 0) == valid, result.stdout + result.stderr)
    print("::notice::PASS version, invalid config, TUN config parse, valid config", flush=True)
    log = root / "run.log"
    with running(cmd, ctl, ipc, log, mixed, origin):
        api(ctl, "/version", auth=False, status=401)
        check(api(ctl, "/")["hello"] == "traffic-monitor-core", "identity")
        for endpoint in (ctl, ipc):
            check(api(endpoint, "/version")["version"] == "1.0.0", "version API")
            check(api(endpoint, "/configs")["mixed-port"] == mixed, "mixed port")
            check(api(endpoint, "/rules")["rules"][0]["proxy"] == "Test", "rule API")
            check(api(endpoint, "/proxies")["proxies"]["Test"]["now"] == "DIRECT", "group API")
        print("::notice::PASS TCP auth and Unix socket, configs, proxies, rules", flush=True)
        proxy(http, origin)
        proxy(mixed, origin, tunnel=True)
        for port in (socksport, mixed):
            with socket.create_connection((HOST, port), timeout=5) as s:
                socks(s, 1, origin)
                # Keep the HTTP request open until the specific SOCKS session is visible.
                # A SOCKS reply can precede asynchronous insertion into /connections.
                s.sendall(b"GET / HTTP/1.0\r\nHost: localhost\r\n")
                source = s.getsockname()[1]
                for _ in range(100):
                    active = api(ipc, "/connections")["connections"] or []
                    if any(
                        int(item["metadata"]["sourcePort"]) == source
                        and int(item["metadata"]["destinationPort"]) == origin
                        for item in active
                    ):
                        break
                    time.sleep(0.02)
                else:
                    raise RuntimeError("SOCKS session not listed within two seconds")
                s.sendall(b"\r\n")
                check(s.makefile("rb").read().split(b"\r\n\r\n", 1)[1] == DATA, "SOCKS download")
            with (
                socket.create_connection((HOST, port), timeout=5) as s,
                socket.socket(type=socket.SOCK_DGRAM) as udp,
            ):
                relay = socks(s, 3, 0)
                udp.settimeout(5)
                for size in (32, 1200):
                    msg = os.urandom(size)
                    packet = b"\0\0\0\1" + socket.inet_aton(HOST) + struct.pack("!H", echo) + msg
                    udp.sendto(packet, (HOST, relay))
                    check(udp.recv(2048) == packet, "SOCKS UDP echo")
        print("::notice::PASS HTTP, CONNECT, SOCKS5 TCP/UDP and mixed listeners", flush=True)
        for tcp in (False, True):
            dns_test(dns, tcp)
        check("up" in api(ipc, "/traffic") and "inuse" in api(ipc, "/memory"), "telemetry")
        check("connections" in websocket_sample(ipc, "/connections"), "connection stream")
        check("up" in websocket_sample(ipc, "/traffic"), "traffic stream")
        print("::notice::PASS Unix WebSocket connections and traffic feeds", flush=True)
        api(ipc, "/proxies/Test", "PUT", {"name": "REJECT"}, 204)
        check(api(ipc, "/proxies/Test")["now"] == "REJECT", "select reject")
        proxy(mixed, origin, reject=True)
        api(ipc, "/proxies/Test", "PUT", {"name": "DIRECT"}, 204)
        proxy(mixed, origin)
        api(ipc, "/configs", "PATCH", {"mode": "direct"}, 204)
        check(api(ipc, "/configs")["mode"].lower() == "direct", "patch mode")
        api(ipc, "/configs", "PUT", {"payload": "rules: [bad]"}, 400)
        proxy(mixed, origin)
        api(ipc, "/configs?force=true", "PUT", {"path": str(conf)}, 204)
        check(api(ipc, "/configs")["mode"].lower() == "rule", "reload")
        print(
            "::notice::PASS DNS TCP/UDP, telemetry, route switch, invalid and valid reload", flush=True
        )
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(lambda _: proxy(mixed, origin), range(64)))
        check(api(ipc, "/connections")["downloadTotal"] >= 64 * len(DATA), "download accounting")
        print("::notice::PASS 64 concurrent-batch HTTP transfers (16 MiB), accounting", flush=True)
    with running(cmd, ctl, ipc, log, mixed, origin):
        proxy(mixed, origin)
    print("::notice::PASS graceful shutdown, restart with same ports and socket", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python3 tests/core.py CORE [CORE...]")
    with (
        serve(Server((HOST, 0), Origin)) as origin,
        serve(socketserver.UDPServer((HOST, 0), Echo)) as echo,
    ):
        for exe in sys.argv[1:]:
            with tempfile.TemporaryDirectory(dir="/tmp", prefix="tm-") as tmp:
                try:
                    exercise(str(Path(exe).resolve()), Path(tmp), origin, echo)
                except Exception as exc:
                    frames = ",".join(
                        f"{f.name}:{f.lineno}" for f in traceback.extract_tb(exc.__traceback__)
                    )
                    print(
                        f"::error::{frames} {type(exc).__name__}: {str(exc)[:250].replace(SECRET, '***')}"
                    )
                    log = Path(tmp) / "run.log"
                    if log.exists():
                        print(log.read_text()[-1800:].replace(SECRET, "***"), file=sys.stderr)
                    raise
