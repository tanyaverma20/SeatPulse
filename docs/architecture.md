# Architecture

Browser (HTML/CSS/JS) → same-origin JSON HTTP API (Python ThreadingHTTPServer) → SQLite file. The browser renders data and sends actions; the server authenticates cookies, resolves role and session scope, validates inputs and owns all transitions. A worker checks expired holds every 15 seconds, and each API transaction also checks expiry. All components run in one process except the browser. Docker packages the server. Compose provides a named persistent volume; the live Render Free service uses ephemeral local SQLite. The candidate verified both roles on the [hosted demo](https://seatpulse-demo.onrender.com).

Reservation request: browser posts session ID and attendee details; server opens BEGIN IMMEDIATE, expires stale holds, resolves token and scope, validates identity and checks duplicate email and active occupancy, inserts registration and immutable history, updates the alert state and commits before returning success. Two simultaneous writers cannot both observe the same last seat. A failed operation rolls back its transaction.

Excluded stretch goals: QR codes, waitlist, reminders, public registration and payment. Correctness and reviewability take priority. No distributed workers or external frontend build pipeline. Production authentication hardening, verified durable public hosting and distributed scalability remain future work.

## What happens at the door

A staff browser submits the registration ID and target status with its session cookie. The handler opens a SQLite transaction and processes overdue holds before resolving the user's token. The transition handler loads the registration, checks assignment to its session and applies the allowed transition. The status update, history insert and occupancy alert change commit together. A competing request sees the committed state when it obtains the write lock. The browser then reloads the server's data. The database remains authoritative when the UI has been open for several minutes.

Dashboard metrics and history use UTC. “Expired this week” starts on Monday at 00:00 UTC. The chart spans today and the preceding thirteen UTC dates, including zero-count days. The default operating views exclude archived events and deleted sessions. An explicit directory session filter lets an organizer inspect preserved records.

A daily report or a backup job belongs outside the HTTP process if added later. The existing expiry loop can safely resume after sleep because it compares stored absolute deadlines.
