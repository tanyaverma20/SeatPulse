"""Run against a new seatpulse_test database prepared with the runtime grants."""

import os
import time
import unittest
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit
import test_integration
from database import connect


@unittest.skipUnless(
    os.getenv("SEATPULSE_TEST_DATABASE_URL"), "PostgreSQL test database not configured"
)
class PostgresTests(test_integration.HttpTests):
    postgres_url = os.getenv("SEATPULSE_TEST_DATABASE_URL")

    @classmethod
    def setUpClass(cls):
        if urlsplit(cls.postgres_url).path != "/seatpulse_test":
            raise RuntimeError(
                "Use a separate, freshly initialized seatpulse_test database"
            )
        with connect(cls.postgres_url) as connection:
            if connection.execute(
                "SELECT EXISTS(SELECT 1 FROM users) AS used"
            ).fetchone()["used"]:
                raise RuntimeError("The PostgreSQL test database must be empty")
        super().setUpClass()

    def test_independent_session_writes_and_last_seat(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from unittest.mock import patch
        import app

        with patch.object(app, "DATABASE_URL", self.postgres_url):
            with app.db() as c:
                session = c.execute(
                    "INSERT INTO sessions(event_id,title,start_time,duration,location,capacity) VALUES(1,'Race','2026-12-09T12:00',60,'Lab',1) RETURNING id"
                ).fetchone()["id"]
            barrier = Barrier(6, timeout=10)

            def book(index):
                with app.db() as c:
                    barrier.wait()
                    try:
                        app.reserve(c, session, "Race", f"race{index}@example.com", 1)
                        return True
                    except app.Error as error:
                        self.assertEqual(str(error), "Session is at capacity")
                        return False

            with app.db() as unrelated:
                app.lock_session(unrelated, 2)
                with ThreadPoolExecutor(max_workers=6) as pool:
                    self.assertEqual(sum(pool.map(book, range(6))), 1)
            with app.db() as c:
                self.assertEqual(app.occupancy(c, session), 1)

    def test_history_permissions_and_rollback(self):
        import psycopg

        with connect(self.postgres_url) as connection:
            for operation in [
                "UPDATE history SET note='changed'",
                "DELETE FROM history",
                "TRUNCATE history",
            ]:
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    with connection.transaction():
                        connection.execute(operation)
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with connection.transaction():
                    connection.execute(
                        "UPDATE registrations SET name='rollback marker' WHERE id=1"
                    )
                    connection.execute(
                        "INSERT INTO history(registration_id,note,at) VALUES(-1,'note','test')"
                    )
            self.assertNotEqual(
                connection.execute(
                    "SELECT name FROM registrations WHERE id=1"
                ).fetchone()["name"],
                "rollback marker",
            )

    def test_worker_expires_without_http_traffic(self):
        organizer = self.login("organizer")
        result = self.call(
            organizer,
            "reserve",
            {"session_id": 2, "name": "Timed", "email": "timed@example.com"},
        )
        with connect(self.postgres_url) as connection:
            deadline = (datetime.now(timezone.utc) + timedelta(seconds=3)).isoformat(
                timespec="seconds"
            )
            connection.execute(
                "UPDATE registrations SET expires_at=%s WHERE id=%s",
                (deadline, result["id"]),
            )
        self.stop()
        self.start()  # startup must recover the stored deadline
        limit = time.monotonic() + 12
        with connect(self.postgres_url) as connection:
            while time.monotonic() < limit:
                row = connection.execute(
                    "SELECT status FROM registrations WHERE id=%s", (result["id"],)
                ).fetchone()
                if row["status"] == "Expired":
                    break
                time.sleep(0.15)
            self.assertEqual(row["status"], "Expired")
            count = connection.execute(
                "SELECT count(*) n FROM history WHERE registration_id=%s AND new_status='Expired'",
                (result["id"],),
            ).fetchone()["n"]
            self.assertEqual(count, 1)
