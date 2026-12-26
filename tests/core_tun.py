"""Exercise utun creation and cleanup on a disposable macOS runner, without routing host traffic."""

import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def interfaces():
    return set(subprocess.check_output(["/sbin/ifconfig", "-l"], text=True).split())


def test(exe):
    before = interfaces()
    with tempfile.TemporaryDirectory() as tmp:
        config = Path(tmp) / "config.yaml"
        config.write_text(
            json.dumps(
                {
                    "tun": {
                        "enable": True,
                        "stack": "gvisor",
                        "auto-route": False,
                        "auto-redirect": False,
                        "auto-detect-interface": False,
                        "dns-mode": "disabled",
                        "dns-hijack": [],
                    },
                    "rules": ["MATCH,REJECT"],
                    "allow-lan": False,
                }
            )
        )
        log = Path(tmp) / "tun.log"
        with log.open("w") as out:
            proc = subprocess.Popen(
                [exe, "-d", tmp, "-f", str(config)], stdout=out, stderr=subprocess.STDOUT
            )
            try:
                for _ in range(100):
                    text = log.read_text()
                    match = re.search(r"Tun adapter listening at: .*?(utun[0-9]+)", text)
                    if match or proc.poll() is not None or "Start TUN listening error" in text:
                        break
                    time.sleep(0.1)
                print(text)
                for line in text.splitlines():
                    if "TUN" in line:
                        print("::notice::" + line)
                if not match or match[1] not in interfaces() - before:
                    raise RuntimeError("expected a new utun interface")
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    raise
        for _ in range(50):
            if proc.returncode == 0 and match[1] not in interfaces():
                return
            time.sleep(0.1)
        raise RuntimeError("utun teardown failed")


if __name__ == "__main__":
    if sys.platform != "darwin":
        raise SystemExit("requires macOS")
    test(sys.argv[1])
