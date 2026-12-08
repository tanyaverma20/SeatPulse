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

On December 8, 2026, both demo roles signed in on Render revision `394359c`. A synthetic reservation and timeline note were written over HTTPS and confirmed directly in production Neon. Both records remained accessible after Render redeployed the same revision as `dep-dcbvp040916s73e7tjdg`. The synthetic hold was cancelled afterward, leaving its audit trail intact.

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

Render Free spins down after inactivity, so the first request may take about a minute. The hosted app uses Neon Free PostgreSQL in Singapore. The fresh demo seed was used for the cutover. Hosted backup restoration and behavior under sustained production load remain unverified. [Render free hosting](https://render.com/docs/free)

## Candidate reflection

| Prompt | Candidate response |
|---|---|
| How much time did you actually spend? | Not yet confirmed by the candidate; the 12-hour brief is a budget, not a measured total. |
| What would you do next with another 12 hours? | Verify PostgreSQL backup and recovery and load-test concurrent check-in and registration workflows. Explore an automated waitlist once reliability is established. |
| What are you least happy with, and why? | The free web service can still have a cold start. Hosted records survived a redeploy, and a backup restore exercise remains outstanding. |
