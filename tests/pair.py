"""Two independent shipped cores, six loopback upstreams, and a TLS origin."""

import contextlib
import http.client
import json
import os
import secrets
import socket
import socketserver
import ssl
import struct
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

from core import (
    DATA,
    HOST,
    SECRET,
    Echo,
    Origin,
    Server,
    api,
    check,
    ports,
    running,
    serve,
    socks,
)


def core_instance(stack, exe, root, control, mixed, origin, extra):
    root.mkdir()
    path = root / "config.yaml"
    ipc = root / "api.sock"
    config = {
        "secret": SECRET,
        "external-controller": f"{HOST}:{control}",
        "mixed-port": mixed,
        "mode": "rule",
        "allow-lan": False,
        "rules": ["MATCH,DIRECT"],
    }
    config.update(extra)
    path.write_text(json.dumps(config))
    stack.enter_context(
        running(
            [exe, "-d", str(root), "-f", str(path), "-ext-ctl-unix", str(ipc)],
            control,
            ipc,
            root / "core.log",
            mixed,
            origin,
        )
    )
    return ipc


def test(root, client, server):
    password = secrets.token_hex(16)
    user = str(uuid.uuid4())
    cert, key = root / "server.pem", root / "key.pem"
    cfg = root / "openssl.conf"
    cfg.write_text(
        "[req]\nprompt=no\ndistinguished_name=dn\nx509_extensions=ext\n"
        "[dn]\nCN=localhost\n[ext]\nsubjectAltName=DNS:localhost,IP:127.0.0.1\n"
        "basicConstraints=critical,CA:TRUE\n"
    )
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-nodes",
            "-newkey",
            "rsa:2048",
            "-days",
            "1",
            "-config",
            str(cfg),
            "-keyout",
            str(key),
            "-out",
            str(cert),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(cert, key)
    origin = Server((HOST, 0), Origin)
    origin.socket = tls.wrap_socket(origin.socket, server_side=True)
    trust = ssl.create_default_context(cafile=str(cert))
    sc, sm, cc, cm, ss, vm, vl, tr = ports(8)
    users = [{"username": "test", "uuid": user}]
    crypto = {"password": password, "cipher": "aes-128-gcm"}
    listeners = [
        dict(type="shadowsocks", port=ss, **crypto),
        {"type": "vmess", "port": vm, "users": users},
        {
            "type": "vless",
            "port": vl,
            "users": users,
            "certificate": cert.read_text(),
            "private-key": key.read_text(),
        },
        {
            "type": "trojan",
            "port": tr,
            "users": [{"username": "test", "password": password}],
            "certificate": cert.read_text(),
            "private-key": key.read_text(),
        },
    ]
    for item in listeners:
        item.update(name="in-" + item["type"], listen=HOST)
        if item["type"] == "shadowsocks":
            item["udp"] = True
    proxies = [
        {"type": "http", "port": sm},
        {"type": "socks5", "port": sm},
        dict(type="ss", port=ss, **crypto),
        {"type": "vmess", "port": vm, "uuid": user, "alterId": 0, "cipher": "auto"},
        {"type": "vless", "port": vl, "uuid": user, "tls": True, "servername": "localhost"},
        {"type": "trojan", "port": tr, "password": password, "sni": "localhost"},
    ]
    for item in proxies:
        item.update(name="out-" + item["type"], server=HOST)
        if item["type"] != "http":
            item["udp"] = True
    names = [item["name"] for item in proxies]
    failures = []
    with contextlib.ExitStack() as stack:
        echo = stack.enter_context(serve(socketserver.UDPServer((HOST, 0), Echo)))
        plain = stack.enter_context(serve(Server((HOST, 0), Origin)))
        secure = stack.enter_context(serve(origin))
        upstream = core_instance(stack, server, root / "server", sc, sm, plain, {"listeners": listeners})
        controller = core_instance(
            stack,
            client,
            root / "client",
            cc,
            cm,
            plain,
            {
                "proxies": proxies,
                "rules": ["MATCH,Select"],
                "tls": {"custom-certifactes": [cert.read_text()]},
                "proxy-groups": [{"name": "Select", "type": "select", "proxies": ["DIRECT"] + names}],
            },
        )
        for name in names:
            try:
                api(controller, "/proxies/Select", "PUT", {"name": name}, 204)
                check(api(controller, "/proxies/Select")["now"] == name, "group change")
                before = api(upstream, "/connections")["downloadTotal"]
                with contextlib.closing(
                    http.client.HTTPSConnection(HOST, cm, timeout=10, context=trust)
                ) as c:
                    c.set_tunnel(HOST, secure)
                    c.request("GET", "/")
                    response = c.getresponse()
                    check(response.status == 200 and response.read() == DATA, "TLS payload")
                for _ in range(20):
                    if api(upstream, "/connections")["downloadTotal"] - before >= len(DATA):
                        break
                    time.sleep(0.05)
                else:
                    raise RuntimeError("no upstream traffic recorded")
                print("::notice::PASS " + name + " HTTPS transfer and upstream accounting", flush=True)
                if name != "out-http":
                    with (
                        socket.create_connection((HOST, cm), timeout=6) as s,
                        socket.socket(type=socket.SOCK_DGRAM) as udp,
                    ):
                        relay = socks(s, 3, 0)
                        udp.settimeout(6)
                        packet = (
                            b"\0\0\0\1"
                            + socket.inet_aton(HOST)
                            + struct.pack("!H", echo)
                            + os.urandom(256)
                        )
                        udp.sendto(packet, (HOST, relay))
                        check(udp.recv(2048) == packet, "UDP payload")
                        print("::notice::PASS " + name + " UDP echo", flush=True)
            except (RuntimeError, OSError, http.client.HTTPException) as exc:
                print(f"::error::{name}: {exc}", flush=True)
                failures.append(name)
    check(not failures, f"failed transfers: {failures}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="tm-") as path:
        test(Path(path), *sys.argv[1:])
