# SeatPulse
**Every Seat Counts.**

SeatPulse is an operations workspace for events with limited-capacity sessions. Organizers manage schedules, capacity, assignments and the attendee directory. Assigned staff handle reservations and admission at the door. Both roles see the same reservation and audit records.

The [live assignment submission](https://seatpulse-demo.onrender.com) is the verified release on Render and Neon. The live release includes SmartQueue, PulsePass, PulseIQ and ConflictGuard. You can also run it locally with synthetic data.

## Run locally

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
2. **PulsePass.** Confirm a second synthetic attendee, choose **Issue pass**, and share the displayed QR or manual code privately. From Registrations, choose **Scan pass**. Use the camera with native QR detection or SeatPulse’s on-demand decoder, or enter the code manually. Staff can redeem passes only for their assigned sessions. A used, rotated or cancelled pass cannot admit an attendee. The confirmation and check-in transitions remain visible in the timeline.
3. **PulseIQ.** Open Dashboard to see utilization, attendance conversion, expiry, recovered seats, waitlist conversion and total demand. The existing 14-day check-in chart and the new cancellation breakdown use audit timestamps. A capacity or queue message reflects current operational data.

4. **ConflictGuard.** Create an overlapping session in the same venue and room, or assign a staff member to two overlapping sessions. The server identifies the conflicting session and its UTC time. A session may start at the exact minute another ends. Room conflicts span events at the same normalized venue; staff conflicts span venues.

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

Local SQLite initializes its schema on startup. The hosted rollout requires the additive PostgreSQL schema before the new code can start.

1. Record the current Render revision and keep Auto-Deploy off. Confirm the target database and runtime role in the provider console. Preserve any production data changes since the last export.
2. Pause writes during the cutover window. Take a custom-format logical PostgreSQL backup using the owner connection supplied through private client configuration, then restore into an isolated database and check row counts, reservation history and runtime grants. Keep the archive private and outside the repository.
3. Apply the checked-in schema as owner with `python database.py` and an owner DATABASE_URL supplied privately to that process. Keep the runtime service pointed at the restricted login. Confirm the new tables can be read and written by that role and the history permissions still reject updates, deletes and truncation.
4. Deploy the approved revision. Confirm health and readiness, sign in as both roles, then test a synthetic booking, queue offer, manual pass redemption and a schedule conflict. Check that the timeline survives a restart before reopening writes.
5. If the release fails, redeploy the previous known-good revision with its existing settings. The additive tables can remain in place. The previous revision does not process waitlists or passes, so reconcile outstanding queue entries and issued passes before resuming admissions. Restore a backup into a separate database if data recovery is required. Reconcile writes since the backup before switching the service to the restored database.

Production followed this procedure. A seven-table logical snapshot was encrypted with Windows DPAPI and restored into temporary password-protected PostgreSQL. The restore matched all rows and five identity sequences. The owner applied the verified additive schema in a transaction and preserved the restricted runtime privileges.

## Verification

- **Earlier Excellence release (PR #2).** 27 local automated checks passed across SQLite and disposable PostgreSQL 16.2. The original ten-goal HTTP workflow passed on both backends. The extended checks covered queue ordering under cancellation and expiry, concurrent booking, duplicate and invalid pass redemption, rotation, staff scope, metrics, readiness, concurrent scheduling edits, and login throttling.
- **Two Chromium runs passed**, one per backend. The browser exercised the organizer queue, staff mobile pass entry, and Escape returning keyboard focus to the waitlist trigger. The audit also checked the skip link, named navigation and dialog landmarks, sign-in labels, selected text contrast at 4.5:1 or better, and the 390 px mobile workflow.
- **Neon migration rehearsal.** On an isolated Neon Free PostgreSQL 18.7 database, the previous release seeded nine registrations. Applying the additive schema twice preserved events, sessions, registrations and history row for row. A test login inheriting the deployed runtime role could write the two new tables and lacked schema creation and history rewrite privileges. All ten cloud checks passed across the initial run and a targeted rerun. The rerun moved the pass test out of a legacy overlapping schedule.
- **Recovery passed** on disposable PostgreSQL. A logical backup restored queue offers and pass audit history into a separate database. The original database also retained these records after a server restart. The history trigger rejected UPDATE, DELETE and TRUNCATE.
- **Local dashboard workload.** Four authenticated clients made 80 successful reads against a restored, seeded PostgreSQL database on Windows loopback. In the release rehearsal, median latency was 76.6 ms, p95 was 95.7 ms, and maximum was 120.9 ms. Total elapsed time was 1.86 s including logins. This was a small read workload.
- **Queue query sample.** PostgreSQL EXPLAIN ANALYZE reported 0.371 ms for the pending-queue lookup on the small fixture. The plan showed a Limit above a Sort. A larger dataset would be needed to assess the partial index's benefit.

## Limits

Camera scanning depends on browser support and permissions. Manual entry is always available. Automatic offers are visible to staff and require ordinary confirmation. Sign-in throttling is per process. It allows eight attempts per normalized account and 120 per socket peer per 60-second window, then returns HTTP 429 with Retry-After. A shared reverse proxy can make the peer ceiling apply across visitors, and restarts reset counters. The targeted browser audit did not cover screen readers or every color combination. The automated browser workflow exercises manual entry and simulated camera input. Local tests do not establish Neon network latency or production capacity.

## Physical-camera check

1. Open [live SeatPulse](https://seatpulse-demo.onrender.com) on HTTPS on a phone whose browser can grant camera access. A phone visiting a plain HTTP LAN address may not have camera access.
2. As organizer, confirm a synthetic attendee in a session assigned to the demo staff user. Open **Issue pass** and display the QR on another screen.
3. On the phone, sign in as the assigned staff user. Open **Registrations → Scan pass → Use camera**, grant permission, and point the camera at the QR. Verify that the code is captured and the camera stops.
4. Select **Check in**. Verify the registration and its timeline. Scan the same QR again and confirm it is rejected. Open the scanner again, dismiss it with **Close**, and verify the camera indicator turns off.
5. Repeat with camera permission denied. Enter the code for a different confirmed synthetic attendee manually and verify admission.

## Production release evidence

On December 8, 2026, the existing Render Free service deployed revision `5f462c8` after PR #2 merged. Auto-Deploy was off. Both `/health` and `/ready` returned HTTP 200.

- Both demo roles signed in. Anonymous access and unassigned staff actions were refused.
- A cancellation promoted the first waiting attendee and reactivated the capacity alert. Assigned staff confirmed the booking and used the manual PulsePass form in a 390 px mobile browser. Invalid codes and replay were rejected, and the audit timeline retained the check-in and note.
- PulseIQ reflected the cancellation and waitlist conversion. ConflictGuard rejected room and staff overlaps. Hosted checks also covered event edit, archive and restore, session edit and logical deletion of a new empty fixture, assignments, directory filters, mixed CSV import and export, and the dashboard.
- Pre-deploy user, event, session, assignment, registration and history records were retained. The synthetic event was archived. Automatic expiry was tested in isolation. The physical phone-camera results are recorded in the reliability release below.

The pre-Excellence rollback target was Render deploy `dep-dcbvp040916s73e7tjdg` at `394359c`. The Excellence deploy is `dep-dcc0kstg1s2s73avatvg`.

## Reliability release

[PR #3](https://github.com/tanyaverma20/SeatPulse/pull/3) passed GitHub Actions and was merged with its commits intact. Render Free deployed `d63e261` on December 9, 2026. Auto-Deploy remained off. The release required no schema changes.

- Hosted checks passed for `/health`, `/ready`, both roles and staff scoping, SmartQueue promotion and capacity alert reactivation, PulsePass software QR decoding with a simulated camera, PulseIQ trends and conversion metrics, and ConflictGuard room and staff overlap rejection.
- Hosted checks also covered event and session management, staff assignment, booking and status changes, registration filters, notes and history, and mixed CSV import and export. Automatic expiry and last-seat concurrency were verified in the regression suite.
- The production Neon comparison retained all 82 existing registrations, 206 audit entries and the other pre-release records. The new synthetic check-in and note were confirmed in Neon and the test event was archived.
- The latest reliability release (PR #3) passed **29 local automated checks**. Axe reported zero tagged violations across 58 audited accessibility states. After batching dashboard queries, dashboard read p95 fell from 238.71 ms to 110.79 ms in the paired local PostgreSQL workload.
- Four authenticated HTTPS dashboard reads succeeded, with a median of 352.4 ms and a range of 291.0–534.4 ms. This was a warm smoke sample.

The candidate reported eight passing physical-camera checks on an iPhone 13 with Safari on the isolated HTTPS preview. The Safari version was unrecorded. Physical Android testing remains open. The preview was suspended after production verification. See the [reliability audit](docs/reliability-audit.md) for evidence and limitations.

The immediate rollback target is Render deploy `dep-dcc0kstg1s2s73avatvg` at `5f462c8`. Redeploy that revision with the existing Neon configuration if a release-critical regression requires rollback. Render Free may take about a minute to wake after inactivity.
