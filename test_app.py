import os, tempfile, unittest, concurrent.futures

os.environ["DEMO_MODE"] = "1"
import app


class CoreTests(unittest.TestCase):
    def setUp(self):
        from unittest.mock import patch

        self.enterContext(patch.object(app, "DATABASE_URL", None))
        self.tmp = tempfile.TemporaryDirectory()
        app.DB = self.tmp.name + "/test.db"
        app.init()

    def tearDown(self):
        self.tmp.cleanup()

    def test_login_limiter_peer_budget_and_expiry(self):
        from unittest.mock import patch

        limiter = app.LoginLimiter(window=60, account_limit=2, peer_limit=3)
        with patch.object(app, "monotonic", return_value=100):
            self.assertEqual(limiter.admit("a", "p"), 0)
            self.assertEqual(limiter.admit("a", "p"), 0)
            self.assertEqual(limiter.admit("a", "q"), 60)
            limiter.authenticated("a")
            self.assertEqual(limiter.admit("b", "p"), 0)
            self.assertEqual(limiter.admit("c", "p"), 60)
        with patch.object(app, "monotonic", return_value=160):
            self.assertEqual(limiter.admit("c", "p"), 0)

    def test_race(self):
        def attempt(i):
            try:
                with app.db() as c:
                    app.reserve(c, 1, "New", f"n{i}@example.com", 1)
                return True
            except app.Error:
                return False

        with app.db() as c:
            app.transition(c, 2, "Cancelled", 1)
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt, range(8))), 1)
        with app.db() as c:
            self.assertEqual(app.occupancy(c, 1), 3)

    def test_alert_reappears(self):
        with app.db() as c:
            c.execute("UPDATE sessions SET dismissed=1 WHERE id=1")
            app.transition(c, 2, "Cancelled", 1)
            app.reserve(c, 1, "New", "new@example.com", 1)
            self.assertEqual(
                app.one(c, "SELECT dismissed FROM sessions WHERE id=1")[0], 0
            )

    def test_expiry_and_history(self):
        with app.db() as c:
            c.execute("UPDATE registrations SET expires_at='2000' WHERE id=2")
            app.expire(c)
            self.assertEqual(
                app.one(c, "SELECT status FROM registrations WHERE id=2")[0], "Expired"
            )
            self.assertEqual(app.occupancy(c, 1), 2)
            with self.assertRaises(Exception):
                c.execute("DELETE FROM history")

    def test_illegal_transition(self):
        with app.db() as c:
            with self.assertRaises(app.Error):
                app.transition(c, 1, "Cancelled", 1)

    def test_staff_access(self):
        with app.db() as c:
            u = app.one(c, "SELECT * FROM users WHERE id=2")
            c.execute("DELETE FROM assignments WHERE session_id=1")
            with self.assertRaises(app.Error):
                app.allowed(c, u, 1)
            with self.assertRaises(app.Error):
                app.dispatch(c, u, "/api/event", {"name": "x"}, "POST")

    def test_csv(self):
        with app.db() as c:
            u = app.one(c, "SELECT * FROM users WHERE id=1")
            r = app.dispatch(
                c,
                u,
                "/api/import",
                {
                    "session_id": 2,
                    "csv": "name,email\nA,a@example.com\nB,wrong\nC,a@example.com\nD,d@example.com",
                },
                "POST",
            )
            self.assertEqual(
                [x["result"] for x in r], ["Created", "Invalid", "Duplicate", "Created"]
            )

    def test_session_edit_and_many_to_many(self):
        with app.db() as c:
            u = app.one(c, "SELECT * FROM users WHERE id=1")
            staff = app.one(c, "SELECT * FROM users WHERE id=2")
            uid = c.execute(
                "INSERT INTO users(email,role,salt,hash) VALUES('other@example.com','staff','salt','hash')"
            ).lastrowid
            app.dispatch(
                c,
                u,
                "/api/assign",
                {"session_id": 1, "user_id": uid, "assigned": True},
                "POST",
            )
            self.assertEqual(
                app.one(c, "SELECT count(*) FROM assignments WHERE session_id=1")[0], 2
            )
            self.assertEqual(
                len(app.dispatch(c, staff, "/api/data", {}, "GET")["sessions"]), 3
            )
            edit = {
                "id": 1,
                "event_id": 1,
                "title": "Renamed",
                "start_time": "2026-12-08T11:00",
                "duration": 75,
                "location": "New Room",
                "capacity": 4,
            }
            app.dispatch(c, u, "/api/session", edit, "POST")
            self.assertEqual(
                app.one(c, "SELECT title FROM sessions WHERE id=1")[0], "Renamed"
            )
            self.assertEqual(app.one(c, "SELECT full FROM sessions WHERE id=1")[0], 0)
            with self.assertRaises(app.Error):
                app.dispatch(c, u, "/api/session", {**edit, "capacity": 2}, "POST")

    def test_demo_credentials_retired(self):
        from unittest.mock import patch

        with app.db() as c:
            c.execute("INSERT INTO tokens VALUES('old-demo-session',1,'2099')")
        with patch.dict(
            os.environ,
            DEMO_MODE="0",
            ORGANIZER_PASSWORD="private-org-test",
            STAFF_PASSWORD="private-staff-test",
        ):
            app.init()
        with app.db() as c:
            user = app.one(c, "SELECT * FROM users WHERE id=1")
            self.assertEqual(
                user["hash"], app.password("private-org-test", user["salt"])
            )
            self.assertIsNone(app.one(c, "SELECT token FROM tokens"))

    def test_calendar_week_and_csv_shape(self):
        with app.db() as c:
            user = app.one(c, "SELECT * FROM users WHERE id=1")
            monday = app.date.fromisoformat(app.now()[:10])
            monday -= app.timedelta(days=monday.weekday())
            for day in (monday, monday - app.timedelta(days=1)):
                c.execute(
                    "INSERT INTO history(registration_id,old_status,new_status,note,at) VALUES(2,'Reserved','Expired','',?)",
                    (day.isoformat(),),
                )
            self.assertEqual(
                app.dispatch(c, user, "/api/data", {}, "GET")["metrics"][2], 1
            )
            report = app.dispatch(
                c,
                user,
                "/api/import",
                {
                    "session_id": 2,
                    "csv": "name,email\nOne,one@example.com,extra\nTwo,two@example.com",
                },
                "POST",
            )
            self.assertEqual([row["result"] for row in report], ["Invalid", "Created"])


if __name__ == "__main__":
    unittest.main()
