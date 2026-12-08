# SeatPulse submission

| Reviewer access | Status |
|---|---|
| Public GitHub repository | [Intended publication address](https://github.com/tanyaverma20/SeatPulse). Local origin configured. Publication unverified. |
| Live application | Pending. The Dockerfile and Render blueprint are prepared. No hosted service or public HTTPS URL was verified during this review. |
| Local review | Follow [RUN.md](RUN.md). Use Python 3.11+ and enable demo mode on a fresh database to load the sample summit. |

## Demo sign-in

| Role | Email | Password |
|---|---|---|
| Organizer | organizer@seatpulse.demo | DemoSeat!2026 |
| Check-in staff | staff@seatpulse.demo | DemoSeat!2026 |

These credentials are intentionally public. Use synthetic attendee data. A clean demo starts with three sessions, nine registrations, and one full session.

## Assignment verification

| Goal | Observed locally |
|---|---|
| 1. Roles | Both accounts signed in through Chrome. Requests from staff to manage an event or session were refused. Logout invalidated the token. |
| 2. Events | An organizer created and edited an event, archived it, found it in the archive and restored it. The HTTP checks also verify default directory and metric scope. |
| 3. Sessions | Created a session through the UI. Automated checks edited capacity, rejected a reduction below occupancy, and deleted a populated session while retaining its timeline. |
| 4. Lifecycle | Reserved, confirmed and checked in through the UI. Tests cover cancellation, illegal moves, expiry and concurrent claims on the last seat. |
| 5. Assignments | Assigned a staff member through the organizer UI and found the session in the staff view. Tests cover multiple staff and revocation. |
| 6. Directory | The API searched, filtered, sorted and paged a session of 20 attendees, returning 15 then 5 rows. The UI opened a session-scoped directory. |
| 7. CSV | Chrome uploaded a mixed file with one creation, one duplicate and two invalid rows. Export downloaded the attendee and status. |
| 8. Dashboard | Role-scoped dashboard rendered on desktop and mobile. Automated checks cover trend length, calendar-week expiry and archival scope. |
| 9. Timeline | Browser showed old/new status and the appended note. Tests cover immutable history and retention across server restart. |
| 10. Alerts | Dismissed a full-session alert. Tests cover a cancellation or expiry freeing a seat and a refill starting a new alert episode. |

On December 8, 2026, all **11 Python tests passed** on Python 3.12.10. Playwright 1.65.3 passed the organizer and check-in staff browser workflow in Chrome 158, including cancellation, replacement booking and check-in at 390 px. The HTTP concurrency test observed one successful reservation and three capacity refusals. The test deliberately aged the reservation deadline to exercise expiry without a thirty-minute wait.

## Hosting and limits

Render Free sleeps after 15 idle minutes and loses local SQLite changes on sleep, restart and redeploy. The initial wake can take about a minute. For durable hosting using the same stack, see the single-VM option in [RUN.md](RUN.md). Container execution, cloud storage and public availability remain unverified.

## Candidate reflection

Actual personal time was not supplied. The estimates in [the plan](docs/plan.md) are a planning budget. The candidate's time and personal reflections remain to be completed before sending.

Engineering priorities for another 12 hours are to verify a public HTTPS deployment and restore a backup on a fresh host. The main technical limitation is the database-wide writer lock on API requests. For a busy check-in desk, measure concurrent directory reads alongside check-in writes before deciding whether to change databases.
