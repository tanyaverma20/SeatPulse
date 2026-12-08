# SeatPulse submission

| Reviewer access | Status |
|---|---|
| Public GitHub repository | [tanyaverma20/SeatPulse](https://github.com/tanyaverma20/SeatPulse) |
| Live application | [Open SeatPulse on Render](https://seatpulse-demo.onrender.com) |
| Local review | Follow [RUN.md](RUN.md). Use Python 3.11+ and enable demo mode on a fresh database to load the sample summit. |

## Demo sign-in

| Role | Email | Password |
|---|---|---|
| Organizer | organizer@seatpulse.demo | DemoSeat!2026 |
| Check-in staff | staff@seatpulse.demo | DemoSeat!2026 |

These credentials are intentionally public. Use synthetic attendee data. A clean demo starts with three sessions, nine registrations, and one full session.

## Hosted verification

The candidate manually signed in to the deployed application as organizer and check-in staff. The dashboard displayed seeded data and occupancy indicators, and each account showed its role-specific controls. Server-side permission denials, concurrent bookings and audit retention were exercised in the local checks below.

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

Render Free spins down after 15 idle minutes. Allow about a minute for the first visit. Its local SQLite file can be lost on spin-down, restart or redeploy. A fresh instance recreates the sample summit. Bookings, notes and alert dismissals made during a demo can disappear. The local process-restart test reused the same file. Hosted recovery from a backup remains unverified. [Render free hosting](https://render.com/docs/free)

A durable PostgreSQL design and its acceptance criteria are documented for a later migration. The submitted application uses SQLite. [Database decision and migration plan](docs/decisions.md#durable-storage-after-submission)

## Candidate reflection

| Prompt | Candidate response |
|---|---|
| How much time did you actually spend? | Not yet confirmed by the candidate; the 12-hour brief is a budget, not a measured total. |
| What would you do next with another 12 hours? | Prioritize durable PostgreSQL storage, preserve transactional capacity checks and immutable audit history, verify backup and recovery, and load-test concurrent check-in and registration workflows. Explore an automated waitlist once reliability is established. |
| What are you least happy with, and why? | The ephemeral SQLite filesystem on Render Free is the main reliability limitation. Local transaction and process-restart tests passed, but hosted records may be lost during infrastructure restarts. The tested deployment was retained rather than introducing an unverified migration. |
