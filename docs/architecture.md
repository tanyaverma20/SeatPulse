# Architecture

The browser sends same-origin JSON requests to a Python HTTP server packaged in Docker and hosted on Render Free. The server authenticates session cookies, validates inputs and enforces organizer and staff permissions. Psycopg connects to Neon PostgreSQL in Singapore using TLS hostname verification and channel binding. The browser receives application data and never receives database credentials. SQLite remains available for local development and uses BEGIN IMMEDIATE to serialize writes.

## Reserving a seat

The organizer or assigned staff member sends a session ID and attendee details. The server locks the PostgreSQL session row, checks scope and expires overdue holds for the session. It checks the normalized email and counts active reservations before inserting. The registration, audit entry and capacity alert update commit together before the server returns success. A competing request waits for the same session lock and sees the committed occupancy before it can claim a seat.

Cancellation, check-in, session deletion, capacity edits and assignment changes use the same session lock. Global expiry sweeps lock due sessions in ascending ID order. The single Render process reconstructs the next hold deadline at startup, and new bookings wake its worker after commit. Request-time checks catch up on holds that expired while the service was asleep.

## Reporting and scope

Dashboard metrics and history use UTC. “Expired this week” starts on Monday at 00:00 UTC. The chart spans today and the preceding thirteen UTC dates, including zero-count days. The default operating views exclude archived events and deleted sessions. An explicit directory session filter lets an organizer inspect preserved records.

The live release includes QR passes and an automated waitlist. External notifications, public self-service registration and payments remain outside the assignment scope. The production backup restored successfully in an isolated PostgreSQL instance. Behavior under sustained production load remains unverified.

## Live enhancement workflows

SmartQueue and PulsePass reuse the PostgreSQL session lock and SQLite write transaction. SmartQueue converts the first waiting entry into a normal timed reservation in the same transaction that releases a seat. PulsePass checks the current digest and staff assignment under the session lock before applying the existing Confirmed → Checked In transition. Mobile browsers with BarcodeDetector and camera permission can scan a pass. Manual entry uses the same endpoint.

The dashboard calculates PulseIQ from role-scoped active sessions, registration statuses, waitlist entries and immutable history. /health remains the HTTP liveness endpoint. /ready checks availability of the two new tables without exposing connection details.

## Scheduling and sign-in safeguards

Schedule edits, assignment changes and venue changes take a PostgreSQL advisory transaction lock before acquiring any session row lock. SQLite uses its existing writer transaction. The server compares half-open UTC intervals, grouping rooms by trimmed, case-insensitive venue and room labels. Scheduling changes can be rejected with the conflicting session title and time. Unchanged legacy schedules are left in place so old records remain editable for unrelated changes.

The HTTP process limits sign-in attempts before opening a database connection. Unknown and known accounts use the same password hash cost. The limiter bounds its in-memory counters and returns Retry-After when it refuses an attempt.

## Reliability candidate

The dashboard groups session registrations and assignments in two scoped queries, then assembles occupancy, status and staff data from the results. PostgreSQL uses the driver to set READ COMMITTED at transaction start. PulsePass loads the fallback decoder from the same origin only when native QR detection is unavailable or fails. Camera decoding is local and preserves the existing server authorization and audit transaction.
