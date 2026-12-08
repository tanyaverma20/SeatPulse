# Architecture

Browser (HTML/CSS/JS) → same-origin JSON HTTP API (Python ThreadingHTTPServer) → SQLite file. The browser renders data and sends actions; the server authenticates cookies, resolves role and session scope, validates inputs and owns all transitions. On this development branch a worker waits until the earliest stored deadline. New bookings wake it. Read requests catch up expired holds, and capacity-sensitive mutations recheck the target session while locked. All components run in one process except the browser. Docker packages the server. Compose provides a named persistent volume; the live Render Free service connects over verified TLS to Neon Free PostgreSQL in Singapore. Its local filesystem is ephemeral. The candidate verified both roles on the [hosted demo](https://seatpulse-demo.onrender.com).

Reservation request: browser posts session ID and attendee details; server opens BEGIN IMMEDIATE, expires stale holds, resolves token and scope, validates identity and checks duplicate email and active occupancy, inserts registration and immutable history, updates the alert state and commits before returning success. Two simultaneous writers cannot both observe the same last seat. A failed operation rolls back its transaction.

Excluded stretch goals: QR codes, waitlist, reminders, public registration and payment. Correctness and reviewability take priority. No distributed workers or external frontend build pipeline. Production authentication hardening, verified durable public hosting and distributed scalability remain future work.

## What happens at the door

A staff browser submits the registration ID and target status with its session cookie. The handler opens a SQLite transaction and processes overdue holds before resolving the user's token. The transition handler loads the registration, checks assignment to its session and applies the allowed transition. The status update, history insert and occupancy alert change commit together. A competing request sees the committed state when it obtains the write lock. The browser then reloads the server's data. The database remains authoritative when the UI has been open for several minutes.

Dashboard metrics and history use UTC. “Expired this week” starts on Monday at 00:00 UTC. The chart spans today and the preceding thirteen UTC dates, including zero-count days. The default operating views exclude archived events and deleted sessions. An explicit directory session filter lets an organizer inspect preserved records.

A daily report or a backup job belongs outside the HTTP process if added later. The existing expiry loop can safely resume after sleep because it compares stored absolute deadlines.

## PostgreSQL development branch

The public submission uses PostgreSQL. The same HTTP API and browser also support SQLite for local development. With DATABASE_URL set, Psycopg opens a short transaction per request. The app rejects an unusable configuration instead of silently creating a local database. SQLite remains available for offline development. The browser has no database credentials or database client.

A PostgreSQL reservation locks its session row, expires overdue holds, checks scope, duplicate email and occupancy, then inserts the registration and audit entry and updates the alert state. The transaction commits before the success response. Cancellation, check-in, deletion, capacity edits and assignment changes use the same session lock. Global expiry sweeps lock due sessions in ascending ID order. READ COMMITTED lets a waiter see the preceding writer's committed occupancy in its next query.

Each process reconstructs the next hold deadline from storage at startup. A successful reservation or CSV import wakes the local worker after commit. Idle periods with no holds require no database polling. The preview is intended for one Render process. Request-time checks also cover time spent asleep.
