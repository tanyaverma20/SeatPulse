# Schema

The table summary applies to PostgreSQL in production and SQLite in local development. Generated IDs use identity columns in PostgreSQL. The SQLite schema uses integer primary keys. Timestamps are ISO text, and generated audit dates and session start times use UTC.

- users: id INTEGER PK, email TEXT UNIQUE, role TEXT CHECK, salt TEXT, hash TEXT.
- tokens: token TEXT PK, user_id INTEGER FK, expires TEXT.
- events: id INTEGER PK, name/description/start_date/end_date/venue TEXT, archived INTEGER flag.
- sessions: id INTEGER PK, event_id INTEGER FK, title/start_time/location TEXT, duration/capacity INTEGER positive, full/dismissed INTEGER flags, deleted_at nullable TEXT.
- assignments: user_id/session_id INTEGER FKs, composite PK.
- registrations: id INTEGER PK, session_id INTEGER FK, name/email/status/reserved_at/expires_at TEXT; unique (session_id,email); status CHECK.
- history: id INTEGER PK, registration_id INTEGER FK, old_status/new_status TEXT nullable, actor_id INTEGER nullable FK, note/at TEXT. Null actor means system. Triggers reject updates and deletes.

One event has many sessions; one session has many registrations; one registration has many history entries; one user has many tokens and can author many history entries. Staff and sessions have a many-to-many assignment relation.

Database constraints enforce identity, references, valid status and positive capacity. Application enforces role, legal transitions, input validity and occupancy inside a transaction with a PostgreSQL session row lock or a SQLite write lock. full/dismissed are deliberately denormalized to track alert episodes. No stored occupancy counter, avoiding drift. Session deletion is logical: deleted_at hides the session, cancels open registrations with audit entries, and removes staff assignments; checked-in and terminal registrations remain available to organizers through an explicit session filter. Existing SQLite databases gain the nullable column on startup.

At 100x scale SQLite's single writer (even reads use BEGIN IMMEDIATE), the expiry scan, per-session queries and substring search would become bottlenecks. Production PostgreSQL already locks the affected session row and indexes reserved hold deadlines. Search and dashboard aggregation are candidates for profiling at higher volume. Audit actor identity is referenced rather than copied; user emails currently cannot be changed.

## Boundaries verified during submission review

A token references a user independently of browser state. Switching an existing public demo account to a private password revokes its existing tokens in the startup transaction. Successful sign-in also removes expired tokens. A role's password hash uses PBKDF2-HMAC-SHA256 and its own random salt.

Occupancy comes from rows in three active statuses. The composite registration index starts with session_id, which helps count active registrations for one session. The expiry worker scans across sessions. PostgreSQL uses a partial index on deadlines for Reserved rows. Audit transitions store the time they were processed. The dashboard counts observed expiry transitions using history.at, while registrations.expires_at holds the deadline.

The HTTP restart test reopens the same SQLite path and retrieves a deleted session and its retained timeline. It tests persistence across process replacement. Volume recovery after host loss remains a separate operational check.

## Earlier PostgreSQL migration proposal

The seven-table model transfers to PostgreSQL with the existing foreign keys, unique constraints and status checks. Use identity keys for SQLite integer primary keys, booleans for integer flags, DATE for event dates and TIMESTAMPTZ for UTC instants. Interpret the existing session-start text as UTC on import. Preserve registration and history IDs, nullable actors, note text, status chronology, and full/dismissed flags. Reset identity sequences after importing explicit IDs. The login-token table can start empty at a planned cutover so users sign in again.

Use a non-owner runtime role with SELECT and INSERT on history and only the sequence privileges it needs. Withhold UPDATE, DELETE, TRUNCATE and schema ownership. Add PostgreSQL triggers that raise on history updates or deletes, and a statement trigger rejecting truncation. Keep migration ownership separate from both application roles. Preserve logical session deletion and foreign keys so removing a session from the UI cannot cascade into the audit trail.

## Implemented PostgreSQL schema

The production PostgreSQL schema, tested locally on PostgreSQL 16 and on Neon 18.7, uses identity primary keys, foreign keys, normalized-email uniqueness, positive capacities, status checks and append-only history. In a deliberate change from the earlier proposal, UTC timestamps remain ISO text and flags remain integers to preserve the current query and JSON contracts. Expiry has an additional partial index over deadlines of Reserved rows. An owner initializes the schema. The application connects as seatpulse_app, with table-specific grants and sequence usage. Only SELECT and INSERT are granted on history. A statement-level trigger raises on UPDATE, DELETE or TRUNCATE even when a statement matches no rows. The schema owner remains a trusted administrator.

The hosted cutover seeded a fresh PostgreSQL database. Earlier SQLite demo records were not imported. Moving real registrations would require a consistent export, ID-preserving import, sequence reset, count and timeline reconciliation, and a tested rollback before enabling writes.

## Production enhancement tables

- `waitlist` has `id` (INTEGER primary key), `session_id` (INTEGER foreign key), `name` and normalized `email` (TEXT), `joined_at` (TEXT), `joined_by` (INTEGER foreign key to users), `offered_at` (nullable TEXT), and `registration_id` (nullable unique INTEGER foreign key). A session and a joining user can each have many waitlist entries. An entry links to at most one registration, and each registration can be linked by at most one entry. The session/email pair is unique. The partial session/ID index covers entries awaiting an offer. A linked reservation remains visible in queue history with its current status.
- `checkin_passes` has `registration_id` (INTEGER primary key and foreign key) and `digest` (unique, non-null TEXT containing a SHA-256 digest). Each registration has at most one current pass. Issuing a new pass replaces that digest. The QR image and plaintext pass are returned only to the authenticated issuer and are not stored. Redemption writes its source into the existing append-only audit timeline.

Use the PostgreSQL schema owner for initialization. The runtime role receives table and sequence privileges required by the two features. Existing history protections stay in effect.

## Scheduling scope

ConflictGuard uses existing event venues, session rooms and times, and the assignments relation. It adds no tables. Archived sessions remain in the conflict scope so an archive cannot conceal a scheduling collision. Logically deleted sessions are excluded. The SQLite and PostgreSQL schemas remain aligned for the two additive enhancement tables.

The production migration verified seven existing tables row for row. The restricted login kept history append privileges and lacked rewrite privileges.
