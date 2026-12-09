# Engineering decisions

## Initial SQLite implementation

1. **Choose:** SQLite BEGIN IMMEDIATE for a single instance. **Reject:** unprotected read-then-write occupancy and distributed locks. **Why:** one transaction serializes writes and avoids overbooking without separate infrastructure. Trade-off: global writer contention.
2. **Choose:** same-origin HTML/JS and Python HTTP API. **Reject:** independent SPA build and API deployment. **Why:** fewer services, no runtime dependencies, straightforward local execution. The standard-library server is not a production-grade edge server.
3. **Choose:** request-time expiry plus periodic worker. **Reject:** browser timers alone. **Why:** the server remains authoritative even when nobody has the session page open; request-time checks cover worker delays and wake-up.
4. **Choose:** append-only audit table with DB triggers. **Reject:** editable notes/status logs and cascading deletion. **Why:** the original records are evidence. Initially restricted deletion when history existed. **Reversed:** logical deletion now hides the session, cancels Reserved/Confirmed records via legal transitions, removes assignments and keeps all immutable history. This reconciles goals 3 and 9 without cascading destructive deletes.
5. **Choose:** per-session full/dismissed state. **Reject:** permanently dismissed alerts or a new alert on every refresh. **Why:** resetting dismissal only on a full-state transition models capacity episodes.
6. **Choose:** initially export raw CSV values. **Later reversed:** prefix formula-like cells with an apostrophe. **Why:** spreadsheet software can interpret untrusted attendee fields as formulas. This change is visible in the export-hardening commit; raw display values are retained in the database.
7. **Choose:** unique normalized attendee email per session, including terminal statuses. **Reject:** silently reopening an old registration. **Why:** the assignment counts already-registered emails as duplicates and does not specify re-registration. A future business decision could allow a new booking attempt linked to the previous one.

8. **Choose:** default dashboard and alert scope excludes archived events and logically deleted sessions. **Reject:** mixing historical sessions into current operating totals. Explicit historical filters retain access for authorized reviewers.
9. **Choose:** single-instance Docker named volume for durable SQLite storage where supported. **Reject:** pretending the free Render filesystem is durable. The initial Render demo used ephemeral local storage. Compose remains an option on a host with retained disk.

## Submission review decisions

- Interpret “this week” as Monday through today in UTC, consistent with the session entry and reporting timezone. A seeded boundary test includes an expiry on Monday and excludes the preceding Sunday.
- Retire the known demo credential and its sessions when an existing demo database is first started with private credentials. Preserve existing private accounts on ordinary restarts. This keeps demo sign-in convenient without carrying public access into private mode.
- Keep the directory query and pagination on the server. Render the same returned records with a stacked layout on narrow screens so staff can reach timeline and check-in actions at the door. Ignore an old directory response if the user has already navigated elsewhere.
- Initially preserve the SQLite transaction model for the take-home. A free VM with retained storage can run this exact stack. Migrating to a network database would require revalidating locking, audit constraints, imports and expiry. Provider details and unverified items are in [the runbook](../RUN.md).

## Why the project moved to PostgreSQL

Before cutover, Neon Free and Supabase Free were evaluated as external database options. Both providers store database records independently of Render's filesystem and support PostgreSQL transactions, row locks, constraints and triggers. SeatPulse needs only a database connection from its Python server. Existing authentication, HTTP endpoints and the browser can stay as they are.

| Free database | Fit for this demo | Operational limit |
|---|---|---|
| Neon Free | No card required. Compute sleeps after five inactive minutes and wakes on the next query with data intact. | 1 GB database storage, 100 CU-hours and 5 GB egress per project. Exhausting monthly compute or egress suspends compute until the allowance resets. [Neon pricing](https://neon.com/pricing) |
| Supabase Free | 500 MB of PostgreSQL storage, sufficient for the sample data. A session pooler supports IPv4 when a direct IPv6 connection is unavailable. | Free projects pause after a week of inactivity, which adds a recovery step for a reviewer visiting later. Two active projects and 5 GB egress on the free plan. [Supabase pricing](https://supabase.com/pricing) · [Connection options](https://supabase.com/docs/guides/database/connecting-to-postgres) |

Neon's short free restore window makes an independent logical backup important. Keep the project on the free plan. The original 15-second expiry poll could prevent compute from sleeping while the web service was active. In the prototype, process overdue reservations on access and wake a worker at the next known hold deadline. An earlier new hold must reschedule that wake. Catch up on startup and before capacity-sensitive requests. Measure usage under idle and active conditions before adopting either service.

### Original migration plan and risks

1. **Build an isolated adapter.** Keep SQLite as the default. In a separate candidate build, use Psycopg and a server-only TLS connection string from the environment. Replace SQLite parameter markers, row factories, PRAGMAs, lastrowid and INSERT OR IGNORE with PostgreSQL equivalents. Use RETURNING for generated IDs, preserve case-insensitive search and normalized-email uniqueness, and adapt UTC date grouping. Keep response fields compatible with the current browser. Bound connection counts and timeouts. [Neon connection pooling](https://neon.com/docs/connect/connection-pooling)
2. **Serialize the last-seat decision.** In a READ COMMITTED transaction, lock the session row with SELECT FOR UPDATE before counting occupancy. After acquiring it, recheck assignment, deletion, expiry and registration status. Reserve, confirm, cancel, check in, import, change capacity, dismiss alerts, modify assignments and delete sessions under the same session-lock convention. Expiry uses that lock too. Write the registration, audit entry and alert transition in the same transaction. Acquire multiple session locks in ascending ID order and retry whole transactions only on known rollback errors. A lost acknowledgement requires reconciliation before replay. [PostgreSQL row locks](https://www.postgresql.org/docs/current/explicit-locking.html)
3. **Preserve row reports and audit evidence.** Handle expected duplicates with a targeted conflict clause or per-row savepoint so a rejected CSV row cannot abort earlier valid rows. Use a separate migration owner to install append-only triggers and grants. The runtime role must fail attempts to update, delete or truncate history. Preserve the old actor, timestamp and status values when copying data. [Schema mapping](schema.md#postgresql-compatibility-notes)
4. **Prove the candidate on disposable data.** Use independent database connections for competing last-seat requests. Verify one winner, expiry versus confirmation, cancellation versus refill, capacity reduction, assignment revocation, mixed imports and atomic rollback of a failed audit write. Check that one session's lock permits booking another. Compare timeline order, UTC metrics and alert dismissals with SQLite. Restart the candidate web process, restore a logical backup into an empty database and compare data again. These are future acceptance checks.
5. **Cut over only after the candidate passes.** Arrange a short write freeze, including expiry processing, and take a consistent SQLite backup before any Render deploy or restart. If a consistent live backup cannot be obtained, defer the cutover or obtain explicit agreement to start with fresh demo data. Load tables in dependency order, preserve IDs and reset sequences. Compare per-table counts, per-session occupancy, history and alert state. Keep the old build and backup until acceptance. Before reopening writes, a failed check can roll back to the saved SQLite snapshot. After PostgreSQL accepts writes, freeze again and reconcile those changes before rolling back.

SeatPulse ultimately cut over to Neon Free using fresh demo data. The hosted redeploy test verified persistence. Quota exhaustion, downtime and backup recovery remain operational risks.

## Deployed PostgreSQL implementation

Cloud testing ran on a separate Neon branch. The existing Render service now uses the production Neon database. Remote connections enforce certificate and hostname verification using an explicit public CA bundle plus channel binding. The Windows libpq system trust store failed the Neon certificate check during cloud verification. The owner's connection is for schema setup; the running server receives only the restricted role. SQLite's BEGIN IMMEDIATE and PostgreSQL's session row locks provide the same last-seat rule at different lock granularities. A six-client barrier test races for one seat while another session is locked.

The two backends share validation, lifecycle and authorization code. Parameterized statements use a small Psycopg adapter, RETURNING supplies generated IDs, and targeted ON CONFLICT handles repeat assignments. The PostgreSQL run caught a dashboard alias syntax difference; the explicit AS alias works on both engines. The container installs the PostgreSQL driver and bundles both schemas.

## SmartQueue, PulsePass and PulseIQ

- Staff add attendees to a full session's queue from the session card. When a seat opens, the earliest entry receives a timed hold. The normal confirmation, expiry and cancellation rules still apply. A hold consumes capacity immediately, which prevents a direct booking from taking the offered seat. Queue updates and reservation history commit together.
- Passes contain 192 bits of random data and can be rotated. Issuance is scoped to confirmed registrations. The QR carries only the opaque code. The application stores a digest and validates it under the session lock, then uses the existing check-in transition for one-time redemption.
- PulseIQ uses explicit denominators. Attendance conversion and expiry divide the corresponding terminal status counts by all registrations in scope. Seats recovered counts expired and cancelled registrations. Waitlist conversion counts queued attendees with a confirmation in their history. Demand is registrations plus unoffered queue entries. Insights are simple rules based on current occupancy and queue length.

## Release safeguards

A shared advisory transaction lock serializes the small set of schedule writes. This prevents two PostgreSQL requests from both observing an empty room or free staff slot. Booking requests continue to use the narrower session lock. A later higher-volume design could partition schedule locks by resource.

The single Render process uses bounded fixed windows for login attempts. Account normalization prevents case variants from bypassing the account limit. The peer limit uses the actual socket address and ignores client-controlled forwarded headers. The trade-off is a shared peer bucket behind a reverse proxy. A distributed limiter would require trusted proxy identity and shared state.

## Reliability audit decisions

The dashboard grouped queries cut read round trips and improved latency over the same loopback fixture. The workload did not justify new indexes, pooling, or a provider migration. PulsePass uses a versioned and lazily loaded ZXing fallback. It adds image-context bytes while keeping the decoder off the normal dashboard load path. See the [measured audit results](reliability-audit.md).
