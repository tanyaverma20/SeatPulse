# SeatPulse
**Every Seat Counts.**

SeatPulse is an operations workspace for events with limited-capacity sessions. Organizers manage schedules, capacity, assignments and the attendee directory. Assigned staff handle reservations and admission at the door. Both roles see the same reservation and audit records.

The [live assignment submission](https://seatpulse-demo.onrender.com) is the verified release on Render and Neon. This walkthrough covers the enhancement branch. Run that branch locally to see SmartQueue, PulsePass and PulseIQ.

## Run the branch locally

Install Python 3.11+ and run the following from the repository root. Use an explicit disposable database path so a workstation with a production environment file cannot accidentally test against production.

```powershell
python -m pip install -r requirements.txt
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
$env:DB_PATH = "seatpulse-review-excellence.db"
$env:DEMO_MODE = "1"
$env:HOST = "127.0.0.1"
python app.py
```

Open [localhost:8000](http://127.0.0.1:8000). The two public demo accounts are `organizer@seatpulse.demo` and `staff@seatpulse.demo`. Both use `DemoSeat!2026`. Use synthetic data.

## Reviewer walkthrough

1. **SmartQueue.** On a full session, choose **Join waitlist** and enter a synthetic attendee. Open **Waitlist** as organizer to see the queue position. Cancel a reserved attendee in the directory. The earliest waiting attendee receives a normal timed reservation, and the queue displays when it was offered and its current status. Confirm it through the directory. There is no external notification delivery.
2. **PulsePass.** Confirm a second synthetic attendee, choose **Issue pass**, and share the displayed QR or manual code privately. From Registrations, choose **Scan pass**. Use the camera on browsers that support QR detection or enter the code manually. Staff can redeem passes only for their assigned sessions. A used, rotated or cancelled pass cannot admit an attendee. The confirmation and check-in transitions remain visible in the timeline.
3. **PulseIQ.** Open Dashboard to see utilization, attendance conversion, expiry, recovered seats, waitlist conversion and total demand. The existing 14-day check-in chart and the new cancellation breakdown use audit timestamps. A capacity or queue message reflects current operational data.

## Screenshots

Captured in local Chromium using synthetic data.

| Dashboard | Organizer waitlist | Mobile check-in |
|---|---|---|
| [Dashboard](docs/screenshots/dashboard.png) | [SmartQueue](docs/screenshots/waitlist.png) | [PulsePass](docs/screenshots/mobile-pulsepass.png) |

## Architecture

```mermaid
flowchart LR
    Browser -->|Same-origin JSON and session cookie| App[SeatPulse HTTP server]
    App -->|Session row lock and transaction| Neon[(PostgreSQL)]
    App -->|Local development| SQLite[(SQLite)]
    Worker[Expiry worker in app process] --> App
```

```mermaid
erDiagram
    USERS ||--o{ TOKENS : authenticates
    USERS ||--o{ ASSIGNMENTS : receives
    EVENTS ||--o{ SESSIONS : contains
    SESSIONS ||--o{ ASSIGNMENTS : grants
    SESSIONS ||--o{ REGISTRATIONS : accepts
    SESSIONS ||--o{ WAITLIST : queues
    USERS ||--o{ WAITLIST : enrolls
    WAITLIST o|--o| REGISTRATIONS : offers
    REGISTRATIONS ||--o{ HISTORY : records
    REGISTRATIONS ||--o| CHECKIN_PASSES : has
```

## Deployment and rollback

Local SQLite initializes its schema on startup. Before deploying the branch against an existing PostgreSQL database, verify a logical backup and apply the additive schema using the PostgreSQL owner by running `python database.py` with an owner URL supplied privately as DATABASE_URL. Do this first on an isolated database. Render must use the restricted application role. Keep the live service on the prior revision until release approval.

Verify `/health` for process liveness and `/ready` for table access. Verify a synthetic booking, queue offer and pass redemption before promoting the release. If application rollout fails, redeploy the prior known-good revision. The added tables can remain in place. Pause writes before a database restore and reconcile changes made after the backup.

## Verification

- **22 automated checks passed** across SQLite and disposable PostgreSQL 16.2. The original ten-goal HTTP workflow passed on both backends. The extended checks covered queue ordering under cancellation and expiry, concurrent booking, duplicate and invalid pass redemption, rotation, staff scope, metrics, and readiness.
- **Two Chromium runs passed**, one per backend. The browser exercised the organizer queue, staff mobile pass entry, and Escape returning keyboard focus to the waitlist trigger.
- **Recovery passed** on disposable PostgreSQL. A logical backup restored queue offers and pass audit history into a separate database. The original database also retained these records after a server restart. The history trigger rejected UPDATE, DELETE and TRUNCATE.
- **Local dashboard workload.** Four authenticated clients made 80 successful reads against a restored, seeded PostgreSQL database on Windows loopback. Median latency was 77.1 ms, p95 was 86.7 ms, and maximum was 96.9 ms. Total elapsed time was 1.79 s including logins. This was a small read workload.
- **Queue query sample.** PostgreSQL EXPLAIN ANALYZE reported 0.12 ms for the pending-queue lookup on the small fixture. The plan showed a Limit above a Sort. A larger dataset would be needed to assess the partial index's benefit.

## Limits

Camera scanning depends on browser support and permissions. Manual entry is always available. Automatic offers are visible to staff and require ordinary confirmation. ConflictGuard, distributed login throttling and a broader security and accessibility audit remain outside this branch. The browser workflow exercises the manual fallback rather than a physical camera. Local tests do not establish Neon network latency or production capacity.
