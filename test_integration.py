"""HTTP tests against an isolated real server (no browser dependency)."""

import os, subprocess, sys, tempfile, time, urllib.request, urllib.error, socket, json, http.cookiejar, unittest
from urllib.parse import urlencode


class HttpTests(unittest.TestCase):
    postgres_url = None

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        cls.base = f"http://127.0.0.1:{port}"
        cls.env = {
            **{k: v for k, v in os.environ.items() if k != "DATABASE_URL"},
            "DEMO_MODE": "1",
            "DB_PATH": cls.tmp.name + "/test.db",
            "PORT": str(port),
        }
        if cls.postgres_url:
            cls.env["DATABASE_URL"] = cls.postgres_url
        cls.start()

    @classmethod
    def start(cls):
        cls.server = subprocess.Popen(
            [sys.executable, "app.py"],
            env=cls.env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(100):
            try:
                urllib.request.urlopen(cls.base + "/health", timeout=1).close()
                return
            except OSError:
                time.sleep(0.1)
        raise RuntimeError("Server did not start")

    @classmethod
    def stop(cls):
        cls.server.terminate()
        cls.server.wait(timeout=10)

    @classmethod
    def tearDownClass(cls):
        cls.stop()
        cls.tmp.cleanup()

    def client(self):
        return urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )

    def call(self, client, path, data=None, query=None, status=200):
        url = self.base + "/api/" + path + ("?" + urlencode(query) if query else "")
        req = urllib.request.Request(
            url,
            data=json.dumps(data).encode() if data is not None else None,
            headers={"Content-Type": "application/json"} if data is not None else {},
        )
        try:
            response = client.open(req, timeout=60 if self.postgres_url else 5)
        except urllib.error.HTTPError as e:
            response = e
        with response:
            body = response.read().decode()
            self.assertEqual(response.status, status, body)
            return body if path == "export" else json.loads(body)

    def login(self, role):
        c = self.client()
        self.call(
            c, "login", {"email": role + "@seatpulse.demo", "password": "DemoSeat!2026"}
        )
        return c

    def test_all_goals(self):
        a = self.login("organizer")
        b = self.login("staff")
        self.call(self.client(), "data", status=401)
        self.call(b, "event", {"name": "Forbidden"}, status=400)
        self.call(
            a,
            "event",
            {
                "name": "QA Conference",
                "description": "QA",
                "start_date": "2026-12-08",
                "end_date": "2026-12-09",
                "venue": "QA Hall",
            },
        )
        d = self.call(a, "data")
        eid = next(e["id"] for e in d["events"] if e["name"] == "QA Conference")
        self.call(
            a,
            "event",
            {
                "id": eid,
                "name": "QA Updated",
                "description": "QA",
                "start_date": "2026-12-08",
                "end_date": "2026-12-09",
                "venue": "QA Hall",
            },
        )
        self.call(
            a,
            "session",
            {
                "event_id": eid,
                "title": "QA Lab",
                "start_time": "2026-12-08T12:00",
                "duration": 60,
                "location": "R1",
                "capacity": 20,
            },
        )
        sid = next(
            s["id"] for s in self.call(a, "data")["sessions"] if s["title"] == "QA Lab"
        )
        self.call(
            b,
            "reserve",
            {"session_id": sid, "name": "Denied", "email": "denied@example.com"},
            status=400,
        )
        self.call(a, "assign", {"session_id": sid, "user_id": 2, "assigned": True})
        self.assertIn(sid, [s["id"] for s in self.call(b, "data")["sessions"]])
        self.call(b, "session", {"id": sid, "capacity": 500}, status=400)
        rid = self.call(
            b,
            "reserve",
            {"session_id": sid, "name": "QA Person", "email": "qa@example.com"},
        )["id"]
        self.call(b, "transition", {"id": rid, "status": "Checked In"}, status=400)
        self.call(b, "transition", {"id": rid, "status": "Confirmed"})
        self.call(b, "transition", {"id": rid, "status": "Checked In"})
        self.call(b, "note", {"id": rid, "note": "Arrived"})
        self.assertEqual(len(self.call(b, "history", query={"id": rid})), 4)
        report = self.call(
            a,
            "import",
            {
                "session_id": sid,
                "csv": "name,email\n"
                + "\n".join(f"QA {i},qa{i}@example.com" for i in range(19))
                + "\nDuplicate,qa@example.com\nInvalid,bad\nOverflow,overflow@example.com",
            },
        )
        self.assertEqual(
            [r["result"] for r in report[-3:]], ["Duplicate", "Invalid", "Invalid"]
        )
        self.assertEqual(sum(r["result"] == "Created" for r in report), 19)
        page = self.call(
            b,
            "registrations",
            query={"session_id": sid, "q": "QA", "sort": "status", "page": 1},
        )
        self.assertEqual(page["total"], 20)
        self.assertEqual(len(page["items"]), 15)
        self.assertEqual(
            len(
                self.call(b, "registrations", query={"session_id": sid, "page": 2})[
                    "items"
                ]
            ),
            5,
        )
        self.assertEqual(
            self.call(
                b, "registrations", query={"event_id": eid, "status": "Checked In"}
            )["total"],
            1,
        )
        self.assertIn(
            "qa@example.com,Checked In",
            self.call(b, "export", query={"session_id": sid}),
        )
        self.assertEqual(len(self.call(a, "data")["trend"]), 14)
        self.call(a, "dismiss", {"session_id": sid})
        self.assertEqual(
            next(s for s in self.call(a, "data")["sessions"] if s["id"] == sid)[
                "dismissed"
            ],
            1,
        )
        r = next(r for r in page["items"] if r["status"] == "Reserved")
        self.call(b, "transition", {"id": r["id"], "status": "Cancelled"})
        self.call(
            b,
            "reserve",
            {"session_id": sid, "name": "Refill", "email": "refill@example.com"},
        )
        self.assertEqual(
            next(s for s in self.call(a, "data")["sessions"] if s["id"] == sid)[
                "dismissed"
            ],
            0,
        )
        before = self.call(a, "data")["metrics"]
        self.call(a, "event", {"id": eid, "archived": 1})
        self.assertEqual(
            self.call(a, "registrations", query={"q": "QA Person"})["total"], 0
        )
        self.assertEqual(self.call(a, "data")["metrics"][3], before[3] - 1)
        self.call(a, "event", {"id": eid, "archived": 0})
        self.assertEqual(
            self.call(a, "registrations", query={"q": "QA Person"})["total"], 1
        )
        self.call(a, "assign", {"session_id": sid, "user_id": 2, "assigned": False})
        self.call(b, "history", query={"id": rid}, status=400)
        self.call(a, "session", {"id": sid, "delete": True})
        data = self.call(a, "data")
        self.assertNotIn(sid, [s["id"] for s in data["sessions"]])
        self.assertIn(sid, [s["id"] for s in data["deleted_sessions"]])
        self.assertEqual(
            self.call(
                a, "registrations", query={"session_id": sid, "status": "Reserved"}
            )["total"],
            0,
        )
        self.assertEqual(len(self.call(a, "history", query={"id": rid})), 4)
        self.call(
            a,
            "reserve",
            {"session_id": sid, "name": "No", "email": "no@example.com"},
            status=400,
        )
        self.stop()
        self.start()
        a = self.login("organizer")
        self.assertIn(sid, [s["id"] for s in self.call(a, "data")["deleted_sessions"]])
        self.assertEqual(len(self.call(a, "history", query={"id": rid})), 4)
        self.call(a, "logout", {})
        self.call(a, "data", status=401)

    def test_expired_hold_releases_last_seat_over_http(self):
        import sqlite3
        from concurrent.futures import ThreadPoolExecutor

        organizer = self.login("organizer")
        self.call(organizer, "dismiss", {"session_id": 1})
        # Age the fixture without sleeping for the real holding window.
        if self.postgres_url:
            from database import connect

            connection = connect(self.postgres_url)
        else:
            connection = sqlite3.connect(self.env["DB_PATH"])
        with connection:
            connection.execute(
                "UPDATE registrations SET expires_at='2000-01-01' WHERE id=2"
            )
        connection.close()

        def book(index):
            client = self.login("staff")
            request = urllib.request.Request(
                self.base + "/api/reserve",
                data=json.dumps(
                    {
                        "session_id": 1,
                        "name": "Concurrent guest",
                        "email": f"race{index}@example.com",
                    }
                ).encode(),
                headers={"Content-Type": "application/json"},
            )
            try:
                with client.open(request, timeout=10) as response:
                    return response.status
            except urllib.error.HTTPError as error:
                with error:
                    self.assertEqual(
                        json.load(error)["error"], "Session is at capacity"
                    )
                    return error.code

        with ThreadPoolExecutor(max_workers=4) as pool:
            statuses = list(pool.map(book, range(4)))
        self.assertCountEqual(statuses, [200, 400, 400, 400])
        session = next(
            s for s in self.call(organizer, "data")["sessions"] if s["id"] == 1
        )
        self.assertEqual(
            (session["occupied"], session["full"], session["dismissed"]), (3, 1, 0)
        )
        history = self.call(organizer, "history", query={"id": 2})
        self.assertEqual(
            (history[-1]["new_status"], history[-1]["actor"]), ("Expired", "System")
        )

    def test_conflictguard_concurrent_room_and_staff_edits(self):
        from concurrent.futures import ThreadPoolExecutor

        a = self.login("organizer")
        event = self.call(a, "data")["events"][0]["id"]
        fields = {
            "event_id": event,
            "start_time": "2030-05-04T09:00",
            "duration": 60,
            "location": "Guard room",
            "capacity": 5,
        }

        def request(title):
            client = self.login("organizer")
            req = urllib.request.Request(
                self.base + "/api/session",
                data=json.dumps(dict(fields, title=title)).encode(),
                headers={"Content-Type": "application/json"},
            )
            try:
                with client.open(req, timeout=20) as response:
                    return response.status
            except urllib.error.HTTPError as error:
                with error:
                    self.assertIn("Room conflict", json.load(error)["error"])
                    return error.code

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(request, ("Guard A", "Guard B")), [200, 400])
        first = next(
            row
            for row in self.call(a, "data")["sessions"]
            if row["title"] in ("Guard A", "Guard B")
        )
        result = self.call(
            a, "session", dict(fields, title="Adjacent", start_time="2030-05-04T10:00")
        )
        self.assertTrue(result["ok"])
        self.call(
            a,
            "session",
            dict(
                fields,
                title="Offset room",
                start_time="2030-05-04T10:30+01:00",
                location=" GUARD ROOM ",
            ),
            status=400,
        )
        self.call(
            a, "session", dict(fields, title="Staff overlap", location="Other room")
        )
        other = next(
            row
            for row in self.call(a, "data")["sessions"]
            if row["title"] == "Staff overlap"
        )
        self.call(
            a, "assign", {"session_id": first["id"], "user_id": 2, "assigned": True}
        )
        error = self.call(
            a,
            "assign",
            {"session_id": other["id"], "user_id": 2, "assigned": True},
            status=400,
        )
        self.assertIn("Staff conflict", error["error"])
        self.call(
            a, "assign", {"session_id": first["id"], "user_id": 2, "assigned": False}
        )
        self.call(
            a, "assign", {"session_id": other["id"], "user_id": 2, "assigned": True}
        )
        error = self.call(
            a,
            "session",
            dict(fields, id=other["id"], title="Staff overlap", location="guard room"),
            status=400,
        )
        self.assertIn("Room conflict", error["error"])
        staff = self.login("staff")
        self.call(staff, "session", dict(fields, title="Forbidden"), status=400)

    def test_login_rate_limit_and_retry_after(self):
        client = self.client()
        for i in range(8):
            self.call(
                client,
                "login",
                {"email": "throttle-probe@example.com", "password": "invalid"},
                status=400,
            )
        request = urllib.request.Request(
            self.base + "/api/login",
            data=json.dumps(
                {"email": "THROTTLE-PROBE@example.com", "password": "invalid"}
            ).encode(),
            headers={
                "Content-Type": "application/json",
                "X-Forwarded-For": "192.0.2.10",
            },
        )
        with self.assertRaises(urllib.error.HTTPError) as response:
            client.open(request, timeout=20)
        with response.exception as error:
            self.assertEqual(error.code, 429)
            self.assertTrue(1 <= int(error.headers["Retry-After"]) <= 60)
        self.assertIsNotNone(self.login("staff"))

    def test_waitlist_expiry_and_concurrent_cancellation(self):
        from concurrent.futures import ThreadPoolExecutor

        a = self.login("organizer")
        staff = self.login("staff")
        data = self.call(a, "data")
        event = data["events"][0]["id"]
        self.call(
            a,
            "session",
            {
                "event_id": event,
                "title": "Queue QA",
                "start_time": "2026-12-09T12:00",
                "duration": 60,
                "location": "Queue QA",
                "capacity": 2,
            },
        )
        sid = next(
            item["id"]
            for item in self.call(a, "data")["sessions"]
            if item["title"] == "Queue QA"
        )
        self.call(a, "assign", {"session_id": sid, "user_id": 2, "assigned": True})
        original = [
            self.call(
                a,
                "reserve",
                {"session_id": sid, "name": label, "email": f"{label}@example.com"},
            )["id"]
            for label in ("original-a", "original-b")
        ]
        self.call(staff, "waitlist", query={"session_id": sid}, status=400)
        for label in ("first", "second"):
            self.call(
                staff,
                "waitlist",
                {"session_id": sid, "name": label, "email": f"{label}@example.com"},
            )
        self.call(
            a,
            "waitlist",
            {"session_id": sid, "name": "Dup", "email": "FIRST@example.com"},
            status=400,
        )
        if self.postgres_url:
            from database import connect

            with connect(self.postgres_url) as c:
                c.execute(
                    "UPDATE registrations SET expires_at='2000-01-01' WHERE id="
                    + str(original[0])
                )
        else:
            import sqlite3

            with sqlite3.connect(self.env["DB_PATH"]) as c:
                c.execute(
                    "UPDATE registrations SET expires_at='2000-01-01' WHERE id="
                    + str(original[0])
                )
            c.close()

        def cancel():
            self.call(
                self.login("staff"),
                "transition",
                {"id": original[1], "status": "Cancelled"},
            )

        def sweep():
            self.call(self.login("organizer"), "data")

        def reserve():
            result = self.call(
                self.login("staff"),
                "reserve",
                {"session_id": sid, "name": "New", "email": "new@example.com"},
                status=400,
            )
            self.assertEqual(result["error"], "Session is at capacity")

        with ThreadPoolExecutor(max_workers=3) as pool:
            tasks = [pool.submit(fn) for fn in (cancel, sweep, reserve)]
            for task in tasks:
                task.result(timeout=20)
        queue = self.call(a, "waitlist", query={"session_id": sid})
        self.assertEqual([row["status"] for row in queue], ["Reserved", "Reserved"])
        regs = self.call(
            a, "registrations", query={"session_id": sid, "status": "Reserved"}
        )["items"]
        self.assertEqual(
            [row["email"] for row in reversed(regs)],
            ["first@example.com", "second@example.com"],
        )

    def test_operational_metrics_and_readiness(self):
        user = self.login("organizer")
        initial = self.call(user, "data")
        target = next(
            session
            for session in initial["sessions"]
            if session["title"] == "Future of FinTech"
        )
        self.call(
            user,
            "session",
            {
                "event_id": target["event_id"],
                "title": "Metrics QA",
                "start_time": "2026-12-09T12:30",
                "duration": 60,
                "location": "Metrics QA",
                "capacity": 1,
            },
        )
        sid = next(
            x["id"]
            for x in self.call(user, "data")["sessions"]
            if x["title"] == "Metrics QA"
        )
        self.call(
            user,
            "reserve",
            {
                "session_id": sid,
                "name": "Metrics original",
                "email": "metrics-original@example.com",
            },
        )
        initial = self.call(user, "data")
        self.call(
            user,
            "waitlist",
            {
                "session_id": sid,
                "name": "Metrics queue",
                "email": "metrics@example.com",
            },
        )
        with_waiter = self.call(user, "data")["intelligence"]
        self.assertEqual(with_waiter["demand"], initial["intelligence"]["demand"] + 1)
        self.assertEqual(with_waiter["waiting"], initial["intelligence"]["waiting"] + 1)
        row = self.call(
            user, "registrations", query={"session_id": sid, "status": "Reserved"}
        )["items"][0]
        self.call(user, "transition", {"id": row["id"], "status": "Cancelled"})
        offered = self.call(
            user, "registrations", query={"session_id": sid, "q": "metrics@example.com"}
        )["items"][0]
        self.call(user, "transition", {"id": offered["id"], "status": "Confirmed"})
        metrics = self.call(user, "data")
        self.assertEqual(
            metrics["intelligence"]["waitlist_converted"],
            initial["intelligence"]["waitlist_converted"] + 1,
        )
        self.assertEqual(
            metrics["intelligence"]["recovered"],
            initial["intelligence"]["recovered"] + 1,
        )
        self.assertEqual(
            sum(d["cancelled"] for d in metrics["trend"]),
            sum(d["cancelled"] for d in initial["trend"]) + 1,
        )
        with urllib.request.urlopen(self.base + "/ready", timeout=5) as response:
            self.assertEqual(json.load(response), {"ready": True})

    def test_dashboard_breakdown_and_assignment_scope(self):
        organizer = self.login("organizer")
        staff = self.login("staff")
        events = self.call(organizer, "data")["events"]
        self.call(
            organizer,
            "session",
            dict(
                event_id=events[0]["id"],
                title="Scoped aggregate QA",
                start_time="2031-08-04T10:00",
                duration=60,
                location="Aggregate QA",
                capacity=5,
            ),
        )
        sid = next(
            s["id"]
            for s in self.call(organizer, "data")["sessions"]
            if s["title"] == "Scoped aggregate QA"
        )
        self.assertNotIn(sid, [s["id"] for s in self.call(staff, "data")["sessions"]])
        self.call(organizer, "assign", dict(session_id=sid, user_id=2, assigned=True))
        first = self.call(
            staff,
            "reserve",
            dict(session_id=sid, name="Active", email="scoped-active@example.com"),
        )["id"]
        second = self.call(
            staff,
            "reserve",
            dict(
                session_id=sid, name="Cancelled", email="scoped-cancelled@example.com"
            ),
        )["id"]
        self.call(staff, "transition", dict(id=first, status="Confirmed"))
        self.call(staff, "transition", dict(id=second, status="Cancelled"))
        view = next(s for s in self.call(staff, "data")["sessions"] if s["id"] == sid)
        self.assertEqual(view["occupied"], 1)
        self.assertEqual(view["staff"], [{"user_id": 2}])
        self.assertEqual(
            {x["status"]: x["count"] for x in view["breakdown"]},
            {"Confirmed": 1, "Cancelled": 1},
        )
        self.call(organizer, "assign", dict(session_id=sid, user_id=2, assigned=False))
        self.assertNotIn(sid, [s["id"] for s in self.call(staff, "data")["sessions"]])

    def test_pulsepass_scope_rotation_and_concurrent_redemption(self):
        from concurrent.futures import ThreadPoolExecutor

        organizer = self.login("organizer")
        staff = self.login("staff")
        data = self.call(organizer, "data")
        self.call(
            organizer,
            "session",
            {
                "event_id": data["events"][0]["id"],
                "title": "PulsePass QA",
                "start_time": "2030-05-04T14:00",
                "duration": 60,
                "location": "Pass QA",
                "capacity": 5,
            },
        )
        sid = next(
            row["id"]
            for row in self.call(organizer, "data")["sessions"]
            if row["title"] == "PulsePass QA"
        )
        self.call(
            organizer, "assign", {"session_id": sid, "user_id": 2, "assigned": True}
        )

        def reserve_confirm(email):
            rid = self.call(
                organizer,
                "reserve",
                {"session_id": sid, "name": "Pass QA", "email": email},
            )["id"]
            self.call(organizer, "transition", {"id": rid, "status": "Confirmed"})
            return rid

        rid = reserve_confirm("pass@example.com")
        old = self.call(organizer, "pass", {"id": rid})
        new = self.call(organizer, "pass", {"id": rid})
        self.assertNotEqual(old["code"], new["code"])
        self.assertRegex(new["qr"], r"^[A-Za-z0-9+/]+=*$")
        for code in ("invalid", old["code"]):
            self.call(staff, "checkin-pass", {"code": code}, status=400)
        self.call(
            organizer, "assign", {"session_id": sid, "user_id": 2, "assigned": False}
        )
        self.call(staff, "pass", {"id": rid}, status=400)
        self.call(staff, "checkin-pass", {"code": new["code"]}, status=400)
        self.call(
            organizer, "assign", {"session_id": sid, "user_id": 2, "assigned": True}
        )

        def redeem(_):
            client = self.login("staff")
            request = urllib.request.Request(
                self.base + "/api/checkin-pass",
                data=json.dumps({"code": new["code"]}).encode(),
                headers={"Content-Type": "application/json"},
            )
            try:
                with client.open(request, timeout=20) as response:
                    return response.status
            except urllib.error.HTTPError as error:
                with error:
                    return error.code

        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertCountEqual(pool.map(redeem, range(4)), [200, 400, 400, 400])
        history = self.call(organizer, "history", query={"id": rid})
        self.assertEqual(sum(row["new_status"] == "Checked In" for row in history), 1)
        self.assertEqual(history[-1]["note"], "PulsePass check-in")
        rid = reserve_confirm("cancel-pass@example.com")
        code = self.call(organizer, "pass", {"id": rid})["code"]
        self.call(organizer, "transition", {"id": rid, "status": "Cancelled"})
        self.call(staff, "checkin-pass", {"code": code}, status=400)


if __name__ == "__main__":
    unittest.main()
