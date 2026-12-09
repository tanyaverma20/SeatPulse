import os, sqlite3, csv, io, secrets, hashlib, hmac, json, re
from datetime import date, datetime, timedelta, timezone
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from contextlib import contextmanager
from collections import Counter, defaultdict
from pathlib import Path
import threading
from time import monotonic
from math import ceil
from database import Postgres, connect, InvalidDatabaseValue, DatabaseUnavailable

runtime_env = Path(__file__).with_name(".env.runtime")
if (
    "DATABASE_URL" not in os.environ
    and "DB_PATH" not in os.environ
    and runtime_env.exists()
):
    from dotenv import load_dotenv

    load_dotenv(runtime_env, override=False, interpolate=False)
DATABASE_URL = os.getenv("DATABASE_URL")
expiry_changed = threading.Event()
DB = os.getenv("DB_PATH", "seatpulse.db")
HOLD = int(os.getenv("HOLD_MINUTES", "30"))
ACTIVE = ("Reserved", "Confirmed", "Checked In")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def password(p, s):
    return hashlib.pbkdf2_hmac("sha256", p.encode(), s.encode(), 200000).hex()


@contextmanager
def db():
    if DATABASE_URL is not None:
        from psycopg import IsolationLevel

        with connect(DATABASE_URL) as connection:
            connection.isolation_level = IsolationLevel.READ_COMMITTED
            yield Postgres(connection)
        return
    c = sqlite3.connect(DB, timeout=20)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("BEGIN IMMEDIATE")
    try:
        yield c
        c.commit()
    except:
        c.rollback()
        raise
    finally:
        c.close()


def rows(c, q, p=()):
    return [dict(r) for r in c.execute(q, p)]


def one(c, q, p=()):
    return c.execute(q, p).fetchone()


def check_schema(c):
    c.execute("""SELECT (SELECT id FROM waitlist LIMIT 0),
        (SELECT registration_id FROM checkin_passes LIMIT 0)""")


def init():
    with db() as c:
        if isinstance(c, Postgres):
            # Multiple instances may start against the same empty database.
            c.execute("SELECT pg_advisory_xact_lock(61721001)")
            check_schema(c)
        else:
            c.executescript(Path(__file__).with_name("schema.sql").read_text())
            if not any(
                r["name"] == "deleted_at"
                for r in c.execute("PRAGMA table_info(sessions)")
            ):
                c.execute("ALTER TABLE sessions ADD COLUMN deleted_at TEXT")
        for role, email, key in [
            ("organizer", "organizer@seatpulse.demo", "ORGANIZER_PASSWORD"),
            ("staff", "staff@seatpulse.demo", "STAFF_PASSWORD"),
        ]:
            p = (
                os.getenv(key, "DemoSeat!2026")
                if os.getenv("DEMO_MODE") == "1"
                else os.getenv(key)
            )
            if not p:
                raise RuntimeError("Set role passwords or DEMO_MODE=1")
            existing = one(c, "SELECT id,salt,hash FROM users WHERE email=?", (email,))
            demo = os.getenv("DEMO_MODE") == "1"
            require(
                demo or p != "DemoSeat!2026",
                "Choose private passwords outside demo mode",
            )
            if existing is None:
                salt = secrets.token_hex(16)
                c.execute(
                    "INSERT INTO users(email,role,salt,hash) VALUES(?,?,?,?)",
                    (email, role, salt, password(p, salt)),
                )
            elif not demo and hmac.compare_digest(
                existing["hash"], password("DemoSeat!2026", existing["salt"])
            ):
                salt = secrets.token_hex(16)
                c.execute(
                    "UPDATE users SET salt=?,hash=? WHERE id=?",
                    (salt, password(p, salt), existing["id"]),
                )
                c.execute("DELETE FROM tokens WHERE user_id=?", (existing["id"],))
        if os.getenv("DEMO_MODE") == "1" and not one(c, "SELECT id FROM events"):
            organizer = one(
                c, "SELECT id FROM users WHERE email='organizer@seatpulse.demo'"
            )["id"]
            staff = one(c, "SELECT id FROM users WHERE email='staff@seatpulse.demo'")[
                "id"
            ]
            day = now()[:10]
            e = c.execute(
                "INSERT INTO events(name,description,start_date,end_date,venue) VALUES(?,?,?,?,?) RETURNING id",
                (
                    "Nexus Business Summit",
                    "Technology and operations conference",
                    day,
                    day,
                    "Convention Centre",
                ),
            ).fetchone()["id"]
            for title, cap, loc, start in [
                ("Future of FinTech", 3, "Hall A", "10:00"),
                ("AI in Enterprise", 20, "Hall B", "14:00"),
                ("Product Innovation Lab", 15, "Studio C", "16:00"),
            ]:
                sid = c.execute(
                    "INSERT INTO sessions(event_id,title,start_time,duration,location,capacity) VALUES(?,?,?,?,?,?) RETURNING id",
                    (e, title, day + "T" + start, 60, loc, cap),
                ).fetchone()["id"]
                c.execute("INSERT INTO assignments VALUES(?,?)", (staff, sid))
                for i in range(3):
                    rid = reserve(
                        c,
                        sid,
                        f"Demo Attendee {i + 1}",
                        f"demo{i + 1}@example.com",
                        organizer,
                    )
                    if i == 0:
                        transition(c, rid, "Confirmed", organizer)
                        transition(c, rid, "Checked In", organizer)


class Error(Exception):
    pass


def require(ok, msg):
    if not ok:
        raise Error(msg)


def audit(c, rid, old, new, actor, note=""):
    c.execute(
        "INSERT INTO history(registration_id,old_status,new_status,actor_id,note,at) VALUES(?,?,?,?,?,?)",
        (rid, old, new, actor, note, now()),
    )


def occupancy(c, sid):
    return one(
        c,
        "SELECT count(*) n FROM registrations WHERE session_id=? AND status IN ('Reserved','Confirmed','Checked In')",
        (sid,),
    )["n"]


def sync(c, sid):
    s = one(c, "SELECT capacity FROM sessions WHERE id=?", (sid,))
    full = occupancy(c, sid) >= s["capacity"]
    c.execute(
        'UPDATE sessions SET "full"=?,dismissed=CASE WHEN "full"<>? THEN 0 ELSE dismissed END WHERE id=?',
        (int(full), int(full), sid),
    )


def lock_session(c, sid):
    if isinstance(c, Postgres):
        c.execute("SELECT id FROM sessions WHERE id=? FOR UPDATE", (sid,)).fetchone()


def expire_session(c, sid):
    # Caller holds the session lock. RETURNING identifies exactly the rows changed.
    changed = c.execute(
        "UPDATE registrations SET status='Expired' WHERE session_id=? "
        "AND status='Reserved' AND expires_at<=? RETURNING id",
        (sid, now()),
    ).fetchall()
    for row in changed:
        audit(c, row["id"], "Reserved", "Expired", None)
    if changed:
        sync(c, sid)
        offer_seats(c, sid)


def expire(c):
    due = rows(
        c,
        "SELECT DISTINCT session_id FROM registrations "
        "WHERE status='Reserved' AND expires_at<=? ORDER BY session_id",
        (now(),),
    )
    for row in due:
        lock_session(c, row["session_id"])
        expire_session(c, row["session_id"])


def attendee_details(name, email):
    name = name.strip()
    email = email.strip().lower()
    require(
        name
        and "\x00" not in name + email
        and re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email),
        "Invalid name or email",
    )
    return name, email


def reserve(c, sid, name, email, actor):
    lock_session(c, sid)
    expire_session(c, sid)
    offer_seats(c, sid)
    name, email = attendee_details(name, email)
    require(
        not one(
            c,
            "SELECT id FROM registrations WHERE session_id=? AND email=?",
            (sid, email),
        ),
        "Duplicate email",
    )
    s = one(
        c, "SELECT capacity FROM sessions WHERE id=? AND deleted_at IS NULL", (sid,)
    )
    require(s and occupancy(c, sid) < s["capacity"], "Session is at capacity")
    return create_reservation(c, sid, name, email, actor)


def create_reservation(c, sid, name, email, actor, note=""):
    t = now()
    expiry = (datetime.now(timezone.utc) + timedelta(minutes=HOLD)).isoformat(
        timespec="seconds"
    )
    rid = c.execute(
        "INSERT INTO registrations(session_id,name,email,status,reserved_at,expires_at) VALUES(?,?,?,'Reserved',?,?) RETURNING id",
        (sid, name, email, t, expiry),
    ).fetchone()["id"]
    audit(c, rid, None, "Reserved", actor, note)
    sync(c, sid)
    return rid


def offer_seats(c, sid):
    # All callers hold the session lock (SQLite already holds the write lock).
    session = one(
        c, "SELECT capacity FROM sessions WHERE id=? AND deleted_at IS NULL", (sid,)
    )
    if not session:
        return
    available = session["capacity"] - occupancy(c, sid)
    if available <= 0:
        return
    pending = rows(
        c,
        "SELECT id,name,email FROM waitlist WHERE session_id=? AND registration_id IS NULL ORDER BY id LIMIT ?",
        (sid, available),
    )
    for entry in pending:
        rid = create_reservation(
            c, sid, entry["name"], entry["email"], None, "Waitlist offer"
        )
        c.execute(
            "UPDATE waitlist SET offered_at=?,registration_id=? WHERE id=?",
            (now(), rid, entry["id"]),
        )


def join_waitlist(c, sid, name, email, user):
    lock_session(c, sid)
    allowed(c, user, sid)
    expire_session(c, sid)
    name, email = attendee_details(name, email)
    session = one(
        c, "SELECT capacity FROM sessions WHERE id=? AND deleted_at IS NULL", (sid,)
    )
    require(
        session and occupancy(c, sid) >= session["capacity"],
        "Waitlisting is available for full sessions",
    )
    require(
        not one(
            c,
            "SELECT id FROM registrations WHERE session_id=? AND email=?",
            (sid, email),
        ),
        "Attendee already registered",
    )
    require(
        not one(
            c, "SELECT id FROM waitlist WHERE session_id=? AND email=?", (sid, email)
        ),
        "Attendee already on waitlist",
    )
    return dict(
        c.execute(
            "INSERT INTO waitlist(session_id,name,email,joined_at,joined_by) VALUES(?,?,?,?,?) RETURNING id",
            (sid, name, email, now(), user["id"]),
        ).fetchone()
    )


def registration_for_action(c, rid, user):
    r = one(c, "SELECT session_id FROM registrations WHERE id=?", (rid,))
    require(r, "Registration not found")
    sid = r["session_id"]
    lock_session(c, sid)
    allowed(c, user, sid)
    require(
        one(c, "SELECT id FROM sessions WHERE id=? AND deleted_at IS NULL", (sid,)),
        "Session deleted",
    )
    return one(c, "SELECT * FROM registrations WHERE id=?", (rid,))


def issue_pass(c, rid, user):
    import base64
    import qrcode
    from qrcode.image.svg import SvgPathImage

    r = registration_for_action(c, rid, user)
    require(
        r["status"] == "Confirmed", "Only confirmed registrations can receive a pass"
    )
    code = secrets.token_urlsafe(24)
    digest = hashlib.sha256(code.encode()).hexdigest()
    c.execute(
        "INSERT INTO checkin_passes(registration_id,digest) VALUES(?,?) ON CONFLICT(registration_id) DO UPDATE SET digest=excluded.digest",
        (rid, digest),
    )
    image = qrcode.make(code, image_factory=SvgPathImage)
    return {"code": code, "qr": base64.b64encode(image.to_string()).decode()}


def redeem_pass(c, code, user):
    require(
        isinstance(code, str) and re.fullmatch(r"[A-Za-z0-9_-]{32}", code.strip()),
        "Invalid pass",
    )
    digest = hashlib.sha256(code.strip().encode()).hexdigest()
    match = one(
        c, "SELECT registration_id FROM checkin_passes WHERE digest=?", (digest,)
    )
    require(match, "Invalid pass")
    rid = match["registration_id"]
    r = registration_for_action(c, rid, user)
    require(
        one(
            c,
            "SELECT registration_id FROM checkin_passes WHERE registration_id=? AND digest=?",
            (rid, digest),
        ),
        "Pass was replaced",
    )
    transition(c, rid, "Checked In", user["id"], note="PulsePass check-in")
    return {"name": r["name"]}


def transition(c, rid, target, actor, *, note="", promote=True):
    r = one(c, "SELECT * FROM registrations WHERE id=?", (rid,))
    require(r, "Registration not found")
    lock_session(c, r["session_id"])
    expire_session(c, r["session_id"])
    old = one(c, "SELECT status FROM registrations WHERE id=?", (rid,))["status"]
    require(
        target
        in {
            "Reserved": ["Confirmed", "Cancelled"],
            "Confirmed": ["Checked In", "Cancelled"],
        }.get(old, []),
        f"Cannot move {old} to {target}",
    )
    c.execute("UPDATE registrations SET status=? WHERE id=?", (target, rid))
    audit(c, rid, old, target, actor, note)
    sync(c, r["session_id"])
    if target == "Cancelled" and promote:
        offer_seats(c, r["session_id"])


def allowed(c, u, sid):
    require(
        one(c, "SELECT id FROM sessions WHERE id=?", (sid,))
        and (
            u["role"] == "organizer"
            or one(
                c,
                "SELECT 1 FROM assignments WHERE user_id=? AND session_id=?",
                (u["id"], sid),
            )
        ),
        "Session unavailable or access denied",
    )


def scope(u):
    return (
        ("1=1", [])
        if u["role"] == "organizer"
        else ("s.id IN (SELECT session_id FROM assignments WHERE user_id=?)", [u["id"]])
    )


def schedule_time(value):
    instant = datetime.fromisoformat(value)
    return (
        instant.replace(tzinfo=timezone.utc)
        if instant.tzinfo is None
        else instant.astimezone(timezone.utc)
    )


def schedule_conflict(
    c, sid, event_id, location, start, duration, *, room=True, staff=()
):
    start = schedule_time(start)
    end = start + timedelta(minutes=duration)
    if room:
        event = one(c, "SELECT venue FROM events WHERE id=?", (event_id,))
        require(event, "Event not found")
        candidates = rows(
            c,
            """SELECT s.id,s.title,s.start_time,s.duration
            FROM sessions s JOIN events e ON e.id=s.event_id
            WHERE s.id<>? AND s.deleted_at IS NULL
            AND lower(trim(s.location))=lower(trim(?))
            AND lower(trim(e.venue))=lower(trim(?))""",
            (sid, location, event["venue"]),
        )
        reject_overlap(candidates, start, end, "Room conflict")
    for user_id in staff:
        candidates = rows(
            c,
            """SELECT s.id,s.title,s.start_time,s.duration
            FROM sessions s JOIN assignments a ON a.session_id=s.id
            WHERE s.id<>? AND s.deleted_at IS NULL AND a.user_id=?""",
            (sid, user_id),
        )
        reject_overlap(candidates, start, end, "Staff conflict")


def reject_overlap(candidates, start, end, label):
    for row in sorted(candidates, key=lambda row: row["id"]):
        other_start = schedule_time(row["start_time"])
        other_end = other_start + timedelta(minutes=row["duration"])
        if start < other_end and other_start < end:
            raise Error(
                f"{label}: {row['title']} overlaps ({other_start:%Y-%m-%d %H:%M} to {other_end:%Y-%m-%d %H:%M} UTC)"
            )


class LoginLimiter:
    """Bounded, single-instance fixed windows. Admission is atomic across threads."""

    def __init__(self, window=60, account_limit=8, peer_limit=120):
        self.window = window
        self.account_limit = account_limit
        self.peer_limit = peer_limit
        self.buckets = {}
        self.lock = threading.Lock()

    def admit(self, account, peer):
        with self.lock:
            now = monotonic()
            for key, (_, deadline) in list(self.buckets.items()):
                if deadline <= now:
                    del self.buckets[key]
            keys = (
                (("account", account), self.account_limit),
                (("peer", peer), self.peer_limit),
            )
            for key, limit in keys:
                count, deadline = self.buckets.get(key, (0, now + self.window))
                if count >= limit:
                    return max(1, ceil(deadline - now))
            if len(self.buckets) >= 8192:
                return self.window
            for key, _ in keys:
                count, deadline = self.buckets.get(key, (0, now + self.window))
                self.buckets[key] = (count + 1, deadline)
            return 0

    def authenticated(self, account):
        with self.lock:
            self.buckets.pop(("account", account), None)


login_limiter = LoginLimiter()


def dispatch(c, u, path, d, method):
    where, p = scope(u)
    org = u["role"] == "organizer"
    sid = int(d.get("session_id", 0) or 0)
    rid = int(d.get("id", 0) or 0)
    if path == "/api/data":
        events = rows(
            c,
            "SELECT * FROM events WHERE "
            + (
                "1=1"
                if org
                else "id IN (SELECT event_id FROM sessions JOIN assignments ON sessions.id=assignments.session_id WHERE user_id=?)"
            ),
            [] if org else [u["id"]],
        )
        ss = rows(
            c,
            f"SELECT s.*,e.name event_name FROM sessions s JOIN events e ON e.id=s.event_id WHERE {where} AND s.deleted_at IS NULL",
            p,
        )
        active_where = (
            where
            + " AND s.deleted_at IS NULL AND s.event_id IN (SELECT id FROM events WHERE archived=0)"
        )
        scoped = where + " AND s.deleted_at IS NULL"
        assignments = defaultdict(list)
        for item in rows(
            c,
            f"""SELECT a.session_id,a.user_id FROM assignments a
                JOIN sessions s ON s.id=a.session_id WHERE {scoped}
                ORDER BY a.user_id""",
            p,
        ):
            assignments[item["session_id"]].append({"user_id": item["user_id"]})
        breakdown = defaultdict(list)
        for item in rows(
            c,
            f"""SELECT r.session_id,r.status,count(*) AS count FROM registrations r
                JOIN sessions s ON s.id=r.session_id WHERE {scoped}
                GROUP BY r.session_id,r.status ORDER BY r.status""",
            p,
        ):
            breakdown[item["session_id"]].append(
                {"status": item["status"], "count": item["count"]}
            )
        active_events = {e["id"] for e in events if not e["archived"]}
        status_totals = Counter()
        active_ss = []
        for session in ss:
            sid = session["id"]
            session["staff"] = assignments[sid]
            session["breakdown"] = breakdown[sid]
            counts = {row["status"]: row["count"] for row in session["breakdown"]}
            session["occupied"] = sum(counts.get(status, 0) for status in ACTIVE)
            if session["event_id"] in active_events:
                active_ss.append(session)
                status_totals.update(counts)
        stats = [
            {"status": status, "count": count}
            for status, count in sorted(status_totals.items())
        ]
        today = now()[:10]
        report_date = date.fromisoformat(today)
        week = (report_date - timedelta(days=report_date.weekday())).isoformat()
        start = (datetime.now(timezone.utc) - timedelta(days=13)).date().isoformat()
        hist = rows(
            c,
            f"SELECT substr(h.at,1,10) AS day,h.new_status,count(*) count FROM history h JOIN registrations r ON r.id=h.registration_id JOIN sessions s ON s.id=r.session_id WHERE {active_where} AND h.at>=? GROUP BY day,h.new_status",
            p + [start],
        )
        trend = [
            {
                "day": (datetime.now(timezone.utc) - timedelta(days=i))
                .date()
                .isoformat(),
                "count": 0,
            }
            for i in range(13, -1, -1)
        ]
        for x in trend:
            x["count"] = sum(
                h["count"]
                for h in hist
                if h["day"] == x["day"] and h["new_status"] == "Checked In"
            )
        queue = one(
            c,
            f"""SELECT count(*) AS joined,
             count(CASE WHEN w.registration_id IS NULL THEN 1 END) AS pending,
             count(CASE WHEN EXISTS (
                 SELECT 1 FROM history h WHERE h.registration_id=w.registration_id
                 AND h.new_status='Confirmed'
             ) THEN 1 END) AS converted
             FROM waitlist w JOIN sessions s ON s.id=w.session_id WHERE {active_where}""",
            p,
        )
        active = {row["status"]: row["count"] for row in stats}
        intelligence = {
            "capacity": sum(s["capacity"] for s in active_ss),
            "occupied": sum(s["occupied"] for s in active_ss),
            "registrations": sum(active.values()),
            "checked_in": active.get("Checked In", 0),
            "expired": active.get("Expired", 0),
            "recovered": active.get("Expired", 0) + active.get("Cancelled", 0),
            "demand": sum(active.values()) + queue["pending"],
            "waitlisted": queue["joined"],
            "waitlist_converted": queue["converted"],
            "waiting": queue["pending"],
        }
        for day in trend:
            day["cancelled"] = sum(
                h["count"]
                for h in hist
                if h["day"] == day["day"] and h["new_status"] == "Cancelled"
            )
        return dict(
            user={"role": u["role"], "email": u["email"]},
            events=events,
            sessions=ss,
            deleted_sessions=rows(
                c,
                "SELECT s.id,s.title,s.event_id FROM sessions s WHERE s.deleted_at IS NOT NULL",
            )
            if org
            else [],
            staff=rows(c, "SELECT id,email FROM users WHERE role='staff'")
            if org
            else [],
            stats=stats,
            trend=trend,
            intelligence=intelligence,
            metrics=[
                sum(s["start_time"][:10] == today for s in active_ss),
                trend[-1]["count"],
                sum(
                    h["count"]
                    for h in hist
                    if h["day"] >= week and h["new_status"] == "Expired"
                ),
                sum(s["full"] for s in active_ss),
            ],
        )
    if path == "/api/registrations":
        w = [where]
        args = list(p)
        if not org or not d.get("session_id"):
            w.append("s.deleted_at IS NULL")
        if not d.get("event_id") and not d.get("session_id"):
            w.append("s.event_id IN (SELECT id FROM events WHERE archived=0)")
        for key, col in [
            ("event_id", "s.event_id"),
            ("session_id", "s.id"),
            ("status", "r.status"),
        ]:
            if d.get(key):
                w.append(col + "=?")
                args.append(d[key])
        if d.get("q"):
            w.append("(LOWER(r.name) LIKE LOWER(?) OR LOWER(r.email) LIKE LOWER(?))")
            args.extend(["%" + d["q"] + "%"] * 2)
        base = (
            " FROM registrations r JOIN sessions s ON s.id=r.session_id WHERE "
            + " AND ".join(w)
        )
        order = {
            "status": "r.status",
            "session": "s.title",
            "reserved": "r.reserved_at",
        }.get(d.get("sort"), "r.reserved_at")
        page = max(1, int(d.get("page", 1)))
        total = one(c, "SELECT count(*) n" + base, args)["n"]
        page = min(page, max(1, (total + 14) // 15))
        return {
            "items": rows(
                c,
                "SELECT r.*,s.title session"
                + base
                + " ORDER BY "
                + order
                + " DESC,r.id DESC LIMIT 15 OFFSET ?",
                args + [(page - 1) * 15],
            ),
            "total": total,
            "page": page,
        }
    if path == "/api/waitlist" and method == "GET":
        require(org, "Organizer required")
        allowed(c, u, sid)
        return rows(
            c,
            "SELECT w.id,w.name,w.email,w.joined_at,w.offered_at,r.status FROM waitlist w LEFT JOIN registrations r ON r.id=w.registration_id WHERE w.session_id=? ORDER BY w.id",
            (sid,),
        )
    if path == "/api/history":
        r = one(c, "SELECT session_id FROM registrations WHERE id=?", (rid,))
        require(r, "Not found")
        allowed(c, u, r["session_id"])
        return rows(
            c,
            "SELECT h.*,coalesce(u.email,'System') actor FROM history h LEFT JOIN users u ON u.id=h.actor_id WHERE registration_id=? ORDER BY h.id",
            (rid,),
        )
    if path == "/api/export":
        allowed(c, u, sid)
        f = io.StringIO()
        w = csv.writer(f)
        w.writerow(["name", "email", "status"])
        w.writerows(
            [
                tuple(("'" + v if v and v[0] in "=+-@\t\r" else v) for v in r.values())
                for r in rows(
                    c,
                    "SELECT name,email,status FROM registrations WHERE session_id=?",
                    (sid,),
                )
            ]
        )
        return f.getvalue()
    require(method == "POST", "Method not allowed")
    if path in [
        "/api/event",
        "/api/session",
        "/api/assign",
        "/api/dismiss",
        "/api/import",
    ]:
        require(org, "Organizer required")
    if path in ("/api/event", "/api/session", "/api/assign") and isinstance(
        c, Postgres
    ):
        c.execute("SELECT pg_advisory_xact_lock(61721002)")
    if path in ("/api/assign", "/api/dismiss", "/api/reserve", "/api/import"):
        lock_session(c, sid)
    if path == "/api/session" and rid:
        lock_session(c, rid)
        expire_session(c, rid)
    if path == "/api/event":
        if rid:
            require(
                one(c, "SELECT id FROM events WHERE id=?", (rid,)), "Event not found"
            )
        if "archived" in d:
            require(rid and d["archived"] in (0, 1), "Invalid archive request")
            c.execute(
                "UPDATE events SET archived=? WHERE id=?", (int(d["archived"]), rid)
            )
        else:
            vals = [
                d.get(k, "").strip()
                for k in ("name", "description", "start_date", "end_date", "venue")
            ]
            require(
                all(vals) and vals[2] <= vals[3], "Required fields or invalid dates"
            )
            require(
                all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) for v in vals[2:4]),
                "Expected YYYY-MM-DD dates",
            )
            date.fromisoformat(vals[2])
            date.fromisoformat(vals[3])
            old_venue = (
                one(c, "SELECT venue FROM events WHERE id=?", (rid,)) if rid else None
            )
            c.execute(
                "UPDATE events SET name=?,description=?,start_date=?,end_date=?,venue=? WHERE id=?"
                if rid
                else "INSERT INTO events(name,description,start_date,end_date,venue) VALUES(?,?,?,?,?)",
                vals + ([rid] if rid else []),
            )
            if old_venue and old_venue["venue"].strip().lower() != vals[4].lower():
                for item in rows(
                    c,
                    "SELECT id,location,start_time,duration FROM sessions WHERE event_id=? AND deleted_at IS NULL",
                    (rid,),
                ):
                    schedule_conflict(
                        c,
                        item["id"],
                        rid,
                        item["location"],
                        item["start_time"],
                        item["duration"],
                    )
    elif path == "/api/session":
        if d.get("delete"):
            require(
                one(
                    c,
                    "SELECT id FROM sessions WHERE id=? AND deleted_at IS NULL",
                    (rid,),
                ),
                "Session not found",
            )
            for r in rows(
                c,
                "SELECT id FROM registrations WHERE session_id=? AND status IN ('Reserved','Confirmed')",
                (rid,),
            ):
                transition(c, r["id"], "Cancelled", u["id"], promote=False)
            c.execute(
                'UPDATE sessions SET deleted_at=?,"full"=0,dismissed=0 WHERE id=?',
                (now(), rid),
            )
            c.execute("DELETE FROM assignments WHERE session_id=?", (rid,))
        else:
            require(
                not rid
                or one(
                    c,
                    "SELECT id FROM sessions WHERE id=? AND deleted_at IS NULL",
                    (rid,),
                ),
                "Session not found",
            )
            vals = [
                int(d["event_id"]),
                d["title"].strip(),
                d["start_time"],
                int(d["duration"]),
                d["location"].strip(),
                int(d["capacity"]),
            ]
            require(
                vals[1] and vals[4] and vals[3] > 0 and vals[5] > 0, "Invalid session"
            )
            previous = (
                one(
                    c,
                    "SELECT event_id,location,start_time,duration FROM sessions WHERE id=?",
                    (rid,),
                )
                if rid
                else None
            )
            time_changed = not previous or (
                schedule_time(previous["start_time"]),
                previous["duration"],
            ) != (schedule_time(vals[2]), vals[3])
            room_changed = (
                not previous
                or time_changed
                or (previous["event_id"], previous["location"].strip().lower())
                != (vals[0], vals[4].lower())
            )
            if room_changed or time_changed:
                staff = (
                    [
                        row["user_id"]
                        for row in rows(
                            c,
                            "SELECT user_id FROM assignments WHERE session_id=?",
                            (rid,),
                        )
                    ]
                    if time_changed
                    else []
                )
                schedule_conflict(
                    c,
                    rid,
                    vals[0],
                    vals[4],
                    vals[2],
                    vals[3],
                    room=room_changed,
                    staff=staff,
                )
            require(
                not rid or vals[5] >= occupancy(c, rid), "Capacity below occupied seats"
            )
            cur = c.execute(
                "UPDATE sessions SET event_id=?,title=?,start_time=?,duration=?,location=?,capacity=? WHERE id=?"
                if rid
                else "INSERT INTO sessions(event_id,title,start_time,duration,location,capacity) VALUES(?,?,?,?,?,?) RETURNING id",
                vals + ([rid] if rid else []),
            )
            session_id = rid or cur.fetchone()["id"]
            sync(c, session_id)
            offer_seats(c, session_id)
    elif path == "/api/assign":
        require(
            one(c, "SELECT id FROM sessions WHERE id=? AND deleted_at IS NULL", (sid,)),
            "Session not found",
        )
        require(isinstance(d.get("assigned"), bool), "Expected an assignment flag")
        uid = int(d["user_id"])
        require(
            one(c, "SELECT id FROM users WHERE id=? AND role='staff'", (uid,)),
            "Invalid staff",
        )
        if d["assigned"] and not one(
            c, "SELECT 1 FROM assignments WHERE user_id=? AND session_id=?", (uid, sid)
        ):
            item = one(
                c,
                "SELECT event_id,location,start_time,duration FROM sessions WHERE id=?",
                (sid,),
            )
            schedule_conflict(
                c,
                sid,
                item["event_id"],
                item["location"],
                item["start_time"],
                item["duration"],
                room=False,
                staff=(uid,),
            )
        c.execute(
            "INSERT INTO assignments VALUES(?,?) ON CONFLICT DO NOTHING"
            if d["assigned"]
            else "DELETE FROM assignments WHERE user_id=? AND session_id=?",
            (uid, sid),
        )
    elif path == "/api/dismiss":
        expire_session(c, sid)
        c.execute('UPDATE sessions SET dismissed=1 WHERE id=? AND "full"=1', (sid,))
    elif path == "/api/waitlist":
        return join_waitlist(c, sid, d["name"], d["email"], u)
    elif path == "/api/pass":
        return issue_pass(c, rid, u)
    elif path == "/api/checkin-pass":
        return redeem_pass(c, d.get("code"), u)
    elif path == "/api/reserve":
        allowed(c, u, sid)
        return {"id": reserve(c, sid, d["name"], d["email"], u["id"])}
    elif path in ["/api/transition", "/api/note"]:
        r = one(c, "SELECT * FROM registrations WHERE id=?", (rid,))
        require(r, "Not found")
        lock_session(c, r["session_id"])
        allowed(c, u, r["session_id"])
        if path.endswith("note"):
            require(d["note"].strip(), "Empty note")
            audit(c, rid, None, None, u["id"], d["note"].strip())
        else:
            require(
                one(
                    c,
                    "SELECT id FROM sessions WHERE id=? AND deleted_at IS NULL",
                    (r["session_id"],),
                ),
                "Session deleted",
            )
            transition(c, rid, d["status"], u["id"])
    elif path == "/api/import":
        allowed(c, u, sid)
        result = []
        reader = csv.DictReader(io.StringIO(d["csv"].lstrip("\ufeff")))
        require(
            reader.fieldnames and {"name", "email"} <= set(reader.fieldnames),
            "CSV needs name,email headers",
        )
        require(
            len(set(reader.fieldnames)) == len(reader.fieldnames),
            "Duplicate CSV header",
        )
        for i, r in enumerate(reader, 2):
            try:
                require(None not in r, "Unexpected extra column")
                reserve(c, sid, r.get("name") or "", r.get("email") or "", u["id"])
                result.append({"row": i, "result": "Created"})
            except Error as e:
                result.append(
                    {
                        "row": i,
                        "result": "Duplicate"
                        if str(e) == "Duplicate email"
                        else "Invalid",
                        "reason": str(e),
                    }
                )
        return result
    else:
        raise Error("Unknown action")
    return {"ok": True}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.handle_request("GET")

    def do_POST(self):
        self.handle_request("POST")

    def reply(
        self,
        status,
        data,
        typ="application/json",
        cookie=None,
        retry_after=None,
        cache="no-store",
    ):
        b = (json.dumps(data) if typ == "application/json" else data).encode()
        self.send_response(status)
        self.send_header("Content-Type", typ + "; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        if retry_after is not None:
            self.send_header("Retry-After", str(retry_after))
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(b)

    def handle_request(self, method):
        url = urlparse(self.path)
        path = url.path
        if path == "/assets/zxing-0.23.0.min.js" and method == "GET":
            asset = Path(__file__).with_name("vendor") / "zxing-0.23.0.min.js"
            return self.reply(
                200,
                asset.read_text(encoding="utf-8"),
                "text/javascript",
                cache="public, max-age=31536000, immutable",
            )
        if path == "/health":
            return self.reply(200, {"ok": True})
        if path == "/ready":
            try:
                with db() as c:
                    check_schema(c)
            except Exception:
                return self.reply(503, {"ready": False})
            return self.reply(200, {"ready": True})
        if path == "/":
            return self.reply(
                200,
                Path(__file__).with_name("index.html").read_text(encoding="utf-8"),
                "text/html",
            )
        try:
            d = {k: v[0] for k, v in parse_qs(url.query).items()}
            token = next(
                (
                    x.strip()[6:]
                    for x in self.headers.get("Cookie", "").split(";")
                    if x.strip().startswith("token=")
                ),
                "",
            )
            cookie = None
            if method == "POST":
                require(
                    self.headers.get("Content-Type", "").startswith("application/json"),
                    "JSON required",
                )
                n = int(self.headers.get("Content-Length", 0))
                require(0 < n <= 2_000_000, "Invalid request length")
                d = json.loads(self.rfile.read(n))
                require(isinstance(d, dict), "Expected a JSON object")
            if path == "/api/login" and method == "POST":
                email = d["email"].lower().strip()
                require(
                    len(email) <= 254
                    and isinstance(d["password"], str)
                    and len(d["password"]) <= 1024,
                    "Invalid credentials",
                )
                retry = login_limiter.admit(email, self.client_address[0])
                if retry:
                    return self.reply(
                        429,
                        {
                            "error": f"Too many sign-in attempts. Try again in {retry} seconds."
                        },
                        retry_after=retry,
                    )
            with db() as c:
                # Read paths only sweep in session-ID order. Mutations expire the
                # target after locking it, avoiding cross-session lock inversions.
                if method == "GET":
                    expire(c)
                if path == "/api/login" and method == "POST":
                    u = one(
                        c,
                        "SELECT * FROM users WHERE email=?",
                        (email,),
                    )
                    digest = password(
                        d["password"],
                        u["salt"] if u else "00000000000000000000000000000000",
                    )
                    require(
                        u and hmac.compare_digest(u["hash"], digest),
                        "Invalid credentials",
                    )
                    c.execute("DELETE FROM tokens WHERE expires<=?", (now(),))
                    token = secrets.token_urlsafe(32)
                    c.execute(
                        "INSERT INTO tokens VALUES(?,?,?)",
                        (
                            token,
                            u["id"],
                            (
                                datetime.now(timezone.utc) + timedelta(hours=12)
                            ).isoformat(timespec="seconds"),
                        ),
                    )
                    result = {"ok": True}
                    cookie = (
                        "token="
                        + token
                        + "; HttpOnly; SameSite=Strict; Path=/; Max-Age=43200"
                        + ("; Secure" if os.getenv("SECURE_COOKIE") == "1" else "")
                    )
                else:
                    u = one(
                        c,
                        "SELECT u.* FROM users u JOIN tokens t ON t.user_id=u.id WHERE t.token=? AND t.expires>?",
                        (token, now()),
                    )
                    if not u:
                        return self.reply(401, {"error": "Sign in required"})
                    if path == "/api/logout" and method == "POST":
                        c.execute("DELETE FROM tokens WHERE token=?", (token,))
                        result = {"ok": True}
                        cookie = "token=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict"
                    else:
                        result = dispatch(c, u, path, d, method)
            if path == "/api/login" and method == "POST":
                login_limiter.authenticated(email)
            if method == "POST":
                expiry_changed.set()
            self.reply(
                200,
                result,
                "text/csv" if path == "/api/export" else "application/json",
                cookie,
            )
        except DatabaseUnavailable:
            self.reply(503, {"error": "Database temporarily unavailable"})
        except (InvalidDatabaseValue, AttributeError, OverflowError, csv.Error):
            self.reply(400, {"error": "Invalid field value"})
        except (Error, ValueError, KeyError, TypeError, sqlite3.IntegrityError) as e:
            self.reply(400, {"error": str(e)})
        except Exception as e:
            print(type(e).__name__, flush=True)
            self.reply(500, {"error": "Unexpected server error"})


def worker():
    while True:
        expiry_changed.clear()
        try:
            with db() as c:
                expire(c)
                deadline = one(
                    c,
                    "SELECT min(expires_at) AS deadline FROM registrations WHERE status='Reserved'",
                )["deadline"]
            delay = (
                None
                if not deadline
                else max(
                    0,
                    (
                        datetime.fromisoformat(deadline) - datetime.now(timezone.utc)
                    ).total_seconds(),
                )
            )
        except Exception as error:
            print("Expiry worker:", type(error).__name__, flush=True)
            delay = 15
        expiry_changed.wait(delay)


if __name__ == "__main__":
    init()
    threading.Thread(target=worker, daemon=True).start()
    ThreadingHTTPServer(
        (os.getenv("HOST", "0.0.0.0"), int(os.getenv("PORT", "8000"))), Handler
    ).serve_forever()
