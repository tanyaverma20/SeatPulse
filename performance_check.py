"""Repeatable bounded write/read workload for a disposable local PostgreSQL database."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import http.cookiejar
import json
import math
import os
import statistics
import time
import urllib.error
import urllib.request

from audit_server import demo_server
from database import connect


class Client:
    def __init__(self, url):
        self.url = url
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        self.call(
            "login", {"email": "organizer@seatpulse.demo", "password": "DemoSeat!2026"}
        )

    def call(self, endpoint, payload=None, expected=(200,)):
        request = urllib.request.Request(
            self.url + "/api/" + endpoint,
            data=None if payload is None else json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"} if payload is not None else {},
        )
        try:
            response = self.opener.open(request, timeout=30)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            result = json.load(response)
            if response.status not in expected:
                raise RuntimeError(f"{endpoint} returned HTTP {response.status}")
            return response.status, result


def distribution(samples, wall, failed=0, rejected=0):
    values = sorted(samples)
    percentile = lambda p: values[max(0, math.ceil(len(values) * p) - 1)]
    return dict(
        requests=len(values) + failed,
        errors=failed,
        expected_refusals=rejected,
        median_ms=round(statistics.median(values), 2) if values else None,
        p95_ms=round(percentile(0.95), 2) if values else None,
        p99_ms=round(percentile(0.99), 2) if values else None,
        requests_per_second=round((len(values) + failed) / wall, 2),
    )


def measure(worker, clients, per_client):
    def execute(index):
        samples = []
        failed = 0
        for iteration in range(per_client):
            start = time.perf_counter()
            try:
                worker(clients[index], index, iteration)
            except (OSError, ValueError, RuntimeError):
                failed += 1
            else:
                samples.append((time.perf_counter() - start) * 1000)
        return samples, failed

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=len(clients)) as pool:
        results = list(pool.map(execute, range(len(clients))))
    wall = time.perf_counter() - start
    report = distribution(
        [value for values, _ in results for value in values],
        wall,
        sum(n for _, n in results),
    )
    if per_client >= 4 and report["errors"] == 0:
        report["first_half_median_ms"] = round(
            statistics.median(
                x for values, _ in results for x in values[: per_client // 2]
            ),
            2,
        )
        report["second_half_median_ms"] = round(
            statistics.median(
                x for values, _ in results for x in values[per_client // 2 :]
            ),
            2,
        )
    return report


def check_idle(dsn):
    with connect(dsn) as c:
        return c.execute("""SELECT count(*) AS n FROM pg_stat_activity
                WHERE datname=current_database() AND pid<>pg_backend_pid()
                AND state='idle in transaction'""").fetchone()["n"]


def workload(dsn, root, iterations):
    startup = {}
    with demo_server(root=root, postgres_url=dsn, startup=startup) as url:
        right_after_start = time.perf_counter()
        with urllib.request.urlopen(url + "/health", timeout=5) as response:
            response.read()
        startup["warm_health_ms"] = round(
            (time.perf_counter() - right_after_start) * 1000, 2
        )
        clients = [Client(url) for _ in range(4)]
        admin = clients[0]
        assert check_idle(dsn) == 0
        admin.call(
            "event",
            dict(
                name="Perf QA",
                description="Synthetic performance fixture",
                venue="Perf Venue",
                start_date="2031-05-05",
                end_date="2031-05-05",
            ),
        )
        event = next(
            e for e in admin.call("data")[1]["events"] if e["name"] == "Perf QA"
        )

        def make(title, capacity):
            admin.call(
                "session",
                dict(
                    event_id=event["id"],
                    title=title,
                    start_time="2031-05-05T12:00",
                    duration=60,
                    location=title,
                    capacity=capacity,
                ),
            )

        make("Write lane", 4 * iterations + 10)
        for n in range(32):
            make(f"Read fixture {n:02d}", 16)
        for i in range(12):
            make(f"Queue fixture {i:02d}", 1)
            make(f"Race fixture {i:02d}", 1)
        index = {s["title"]: s["id"] for s in admin.call("data")[1]["sessions"]}
        lane = index["Write lane"]
        for i in range(16):
            items = "name,email\n" + "\n".join(
                f"Fixture {j},f{j}@example.com" for j in range(12)
            )
            report = admin.call(
                "import", dict(session_id=index[f"Read fixture {i:02d}"], csv=items)
            )[1]
            assert all(row["result"] == "Created" for row in report)

        def reserve(client, sid, address):
            return client.call(
                "reserve",
                dict(session_id=sid, name="Performance fixture", email=address),
            )[1]["id"]

        ids = {}
        out = {
            "setup": dict(
                sessions=len(index),
                seeded_fixture_registrations=192,
                clients=len(clients),
            ),
            "startup": startup,
        }
        out["dashboard"] = measure(
            lambda c, _, __: c.call("data"), clients, iterations * 5
        )

        def create(c, k, i):
            ids[k, i] = reserve(c, lane, f"write-{k}-{i}@example.com")

        out["reservation"] = measure(create, clients, iterations)
        assert out["reservation"]["errors"] == 0
        for rid in ids.values():
            admin.call("transition", dict(id=rid, status="Confirmed"))
        out["checkin"] = measure(
            lambda c, k, i: c.call(
                "transition", dict(id=ids[k, i], status="Checked In")
            ),
            clients,
            iterations,
        )
        queue = {}
        for j in range(12):
            sid = index[f"Queue fixture {j:02d}"]
            queue[j] = reserve(admin, sid, f"hold{j}@example.com")
            admin.call(
                "waitlist",
                dict(
                    session_id=sid, name="Queue fixture", email=f"queued{j}@example.com"
                ),
            )
        out["promotion"] = measure(
            lambda c, k, i: c.call(
                "transition", dict(id=queue[k * 3 + i], status="Cancelled")
            ),
            clients,
            3,
        )
        for j in range(12):
            entry = admin.call(
                f"waitlist?session_id={index[f'Queue fixture {j:02d}']}"
            )[1][0]
            assert entry["status"] == "Reserved"
        samples = []
        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=4) as pool:
            for j in range(12):
                sid = index[f"Race fixture {j:02d}"]

                def attempt(k):
                    t = time.perf_counter()
                    status, payload = clients[k].call(
                        "reserve",
                        dict(
                            session_id=sid,
                            name="Race fixture",
                            email=f"race-{k}@example.com",
                        ),
                        (200, 400),
                    )
                    if status == 400:
                        assert payload["error"] == "Session is at capacity"
                    return status, (time.perf_counter() - t) * 1000

                result = list(pool.map(attempt, range(4)))
                assert sorted(x[0] for x in result) == [200, 400, 400, 400]
                samples.extend(x[1] for x in result)
        out["last_seat"] = distribution(
            samples, time.perf_counter() - start, rejected=36
        )
        out["db_idle_in_transaction"] = check_idle(dsn)
        with connect(dsn) as c:
            out["db_connections_after"] = c.execute(
                "SELECT count(*) n FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid()"
            ).fetchone()["n"]
            out["deadlocks"] = c.execute(
                "SELECT deadlocks FROM pg_stat_database WHERE datname=current_database()"
            ).fetchone()["deadlocks"]
            result = c.execute("""EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)
                 SELECT session_id,status,count(*) FROM registrations GROUP BY session_id,status""").fetchone()[
                "QUERY PLAN"
            ][0]
            out["plan"] = {
                "node": result["Plan"]["Node Type"],
                "execution_ms": result["Execution Time"],
            }
        assert all(
            out[k]["errors"] == 0
            for k in ("dashboard", "reservation", "checkin", "promotion", "last_seat")
        )
        assert (
            out["db_connections_after"] == 0
            and out["db_idle_in_transaction"] == 0
            and out["deadlocks"] == 0
        )
        pid = startup.pop("_pid")
        try:
            import psutil
        except ImportError:
            pass
        else:
            process = psutil.Process(pid)
            processes = [process, *process.children(recursive=True)]
            cpu_seconds = 0
            rss = 0
            for member in processes:
                try:
                    cpu = member.cpu_times()
                    memory = member.memory_info().rss
                except psutil.NoSuchProcess:
                    continue
                cpu_seconds += cpu.user + cpu.system
                rss += memory
            out["app_resources_at_end"] = {
                "rss_mib": round(rss / 1024**2, 2),
                "cpu_seconds": round(cpu_seconds, 2),
            }
        return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-root")
    parser.add_argument("--iterations", type=int, default=25)
    options = parser.parse_args()
    if not 1 <= options.iterations <= 100:
        parser.error("iterations must be between 1 and 100")
    dsn = os.environ["SEATPULSE_PERF_DATABASE_URL"]
    from urllib.parse import urlsplit

    dest = urlsplit(dsn)
    if (
        dest.hostname not in ("127.0.0.1", "localhost", "::1")
        or dest.path != "/seatpulse_perf"
    ):
        parser.error("Use a disposable local seatpulse_perf database")
    with connect(dsn) as c:
        if c.execute("SELECT EXISTS (SELECT 1 FROM users) AS used").fetchone()["used"]:
            parser.error("Performance database must be freshly initialized")
    print(json.dumps(workload(dsn, options.app_root, options.iterations), indent=2))
