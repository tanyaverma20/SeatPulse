# Decisions — generated draft for candidate review

1. **Choose:** SQLite BEGIN IMMEDIATE for a single instance. **Reject:** unprotected read-then-write occupancy and distributed locks. **Why:** one transaction serializes writes and avoids overbooking without separate infrastructure. Trade-off: global writer contention.
2. **Choose:** same-origin HTML/JS and Python HTTP API. **Reject:** independent SPA build and API deployment. **Why:** fewer services, no runtime dependencies, straightforward local execution. The standard-library server is not a production-grade edge server.
3. **Choose:** request-time expiry plus periodic worker. **Reject:** browser timers alone. **Why:** the server remains authoritative even when nobody has the session page open; request-time checks cover worker delays and wake-up.
4. **Choose:** append-only audit table with DB triggers. **Reject:** editable notes/status logs and cascading deletion. **Why:** the original records are evidence. Initially restricted deletion when history existed. **Reversed:** logical deletion now hides the session, cancels Reserved/Confirmed records via legal transitions, removes assignments and keeps all immutable history. This reconciles goals 3 and 9 without cascading destructive deletes.
5. **Choose:** per-session full/dismissed state. **Reject:** permanently dismissed alerts or a new alert on every refresh. **Why:** resetting dismissal only on a full-state transition models capacity episodes.
6. **Choose:** initially export raw CSV values. **Later reversed:** prefix formula-like cells with an apostrophe. **Why:** spreadsheet software can interpret untrusted attendee fields as formulas. This change is visible in the export-hardening commit; raw display values are retained in the database.
7. **Choose:** unique normalized attendee email per session, including terminal statuses. **Reject:** silently reopening an old registration. **Why:** the assignment counts already-registered emails as duplicates and does not specify re-registration. A future business decision could allow a new booking attempt linked to the previous one.

8. **Choose:** default dashboard and alert scope excludes archived events and logically deleted sessions. **Reject:** mixing historical sessions into current operating totals. Explicit historical filters retain access for authorized reviewers.
9. **Choose:** single-instance Docker named volume for durable SQLite storage where supported. **Reject:** pretending the free Render filesystem is durable. The Render route is a fallback demo; verify host storage policy before choosing the final deployment.

## Submission review decisions

- Interpret “this week” as Monday through today in UTC, consistent with the session entry and reporting timezone. A seeded boundary test includes an expiry on Monday and excludes the preceding Sunday.
- Retire the known demo credential and its sessions when an existing demo database is first started with private credentials. Preserve existing private accounts on ordinary restarts. This keeps demo sign-in convenient without carrying public access into private mode.
- Keep the directory query and pagination on the server. Render the same returned records with a stacked layout on narrow screens so staff can reach timeline and check-in actions at the door. Ignore an old directory response if the user has already navigated elsewhere.
- Preserve the SQLite transaction model for the take-home. A free VM with retained storage can run this exact stack. Migrating to a network database would require revalidating locking, audit constraints, imports and expiry. Provider details and unverified items are in [the runbook](../RUN.md).
