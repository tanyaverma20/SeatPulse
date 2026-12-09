"""Start an isolated HTTP server for browser audits and performance runs."""

import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def demo_server(*, root=None, postgres_url=None, startup=None):
    root = Path(root or os.getenv("AUDIT_APP_ROOT") or Path(__file__).parent).resolve()
    with tempfile.TemporaryDirectory(prefix="seatpulse-audit-") as tmp:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
        env.update(
            DEMO_MODE="1",
            HOST="127.0.0.1",
            PORT=str(port),
            DB_PATH=str(Path(tmp) / "demo.db"),
        )
        env.pop("SECURE_COOKIE", None)
        if postgres_url:
            from urllib.parse import urlsplit

            target = urlsplit(postgres_url)
            if (
                target.hostname not in ("127.0.0.1", "localhost", "::1")
                or target.path != "/seatpulse_perf"
            ):
                raise ValueError(
                    "Performance writes require a disposable loopback seatpulse_perf database"
                )
            env["DATABASE_URL"] = postgres_url
        url = f"http://127.0.0.1:{port}"
        start = time.perf_counter()
        child = subprocess.Popen(
            [sys.executable, "app.py"],
            cwd=root,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            for _ in range(300):
                if child.poll() is not None:
                    raise RuntimeError("Audit server stopped during startup")
                try:
                    with urllib.request.urlopen(url + "/health", timeout=1) as response:
                        response.read()
                    break
                except OSError:
                    time.sleep(0.025)
            else:
                raise RuntimeError("Audit server did not respond")
            if startup is not None:
                startup["process_ms"] = (time.perf_counter() - start) * 1000
                startup["_pid"] = child.pid
            yield url
        finally:
            child.terminate()
            child.wait(timeout=10)
