# Architecture

Browser (HTML/CSS/JS) → same-origin JSON HTTP API (Python ThreadingHTTPServer) → SQLite file. The browser renders data and sends actions; the server authenticates cookies, resolves role and session scope, validates inputs and owns all transitions. A worker checks expired holds every 15 seconds, and each API transaction also checks expiry. All components run in one process except the browser. Docker packages the server. Compose provides a named persistent volume; the Render free demonstration configuration may still lose data when the host replaces its filesystem. No external deployment has been verified.

Reservation request: browser posts session ID and attendee details; server opens BEGIN IMMEDIATE, expires stale holds, resolves token and scope, validates identity and checks duplicate email and active occupancy, inserts registration and immutable history, updates the alert state and commits before returning success. Two simultaneous writers cannot both observe the same last seat. A failed operation rolls back its transaction.

Excluded stretch goals: QR codes, waitlist, reminders, public registration and payment. Correctness and reviewability take priority. No distributed workers or external frontend build pipeline. Production authentication hardening, verified durable public hosting and distributed scalability remain future work.
