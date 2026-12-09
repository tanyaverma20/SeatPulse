# SeatPulse submission

| Reviewer access | Status |
|---|---|
| Public GitHub repository | [tanyaverma20/SeatPulse](https://github.com/tanyaverma20/SeatPulse) |
| Live application | [Open SeatPulse on Render](https://seatpulse-demo.onrender.com) |
| Local review | Follow [RUN.md](RUN.md). Use Python 3.11+ and enable demo mode on a fresh database to load the sample summit. |

## Technology Stack

| Area | Technologies |
|---|---|
| Frontend | HTML5, CSS3 and vanilla JavaScript |
| Backend | Python 3.11+ and the standard-library HTTP server (`http.server`) |
| Production database | Neon PostgreSQL |
| Local database | SQLite |
| PostgreSQL driver | Psycopg |
| QR decoding | Native `BarcodeDetector` with a ZXing fallback |
| Testing | Python automated tests (`unittest`), Playwright, Chromium and axe-core |
| Containerization | Docker |
| Hosting | Render Free and Neon Free |
| Version control and CI | Git, GitHub and GitHub Actions |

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

All **10 mandatory requirements** are implemented.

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

The earlier SeatPulse Excellence release (PR #2) passed **27 local automated checks** across SQLite and PostgreSQL and **10 checks on isolated Neon** across the initial run and targeted rerun. The original ten-goal workflow passed on both local backends. In the Neon last-seat test, exactly one of six concurrent clients succeeded. The runtime role could not update, delete or truncate history, and the audit trigger blocked those same operations when tested through the schema owner.

Playwright completed the organizer and check-in staff workflows in desktop Chrome and at a 390 px mobile viewport. The checks included CSV import and export, booking, cancellation, check-in and timeline notes.

## Hosting and limits

Render Free spins down after inactivity, so the first request may take about a minute. The hosted app uses Neon Free PostgreSQL in Singapore. The earlier SQLite-to-Neon cutover used fresh demo data. The Excellence release preserved the existing PostgreSQL records. A production backup restored successfully into a temporary PostgreSQL instance, with all seven tables and five identity sequences verified. Sustained production load remains unverified. Both services use free tiers, and no paid resources were purchased. [Render free hosting](https://render.com/docs/free)

## Candidate reflection

| Prompt | Candidate response |
|---|---|
| How much time did you actually spend? | I spent approximately 4 hours actively working on this assignment. My time was primarily spent understanding the requirements, reviewing the implementation, testing registration workflows, resolving deployment challenges, and validating the application's reliability. I used AI-assisted development tools to accelerate implementation while focusing on reviewing the changes, making technical decisions, and verifying the results through automated and manual testing. |
| What would you do next with another 12 hours? | With another 12 hours, I would focus on production scalability, observability, and broader device compatibility. I would conduct longer-duration load tests in an isolated cloud environment, introduce structured monitoring and performance alerts, and implement external notifications for SmartQueue waitlist offers. I would also extend physical QR testing to Android devices and conduct screen-reader testing to improve accessibility. My priority would be strengthening reliability and operational readiness rather than simply adding more features. |
| What are you least happy with, and why? | I am least satisfied with the cold-start latency associated with free-tier hosting, as it can affect the user's first experience despite the application performing well once active. Although physical QR scanning was successfully verified on an iPhone 13 with Safari and automated accessibility checks passed, I would prefer broader device and assistive-technology coverage. These limitations reflect areas where further real-world validation would strengthen the application's production readiness. |

## SeatPulse Excellence production release

On December 8, 2026, the existing Render Free service deployed revision `5f462c8` after PR #2 merged. Auto-Deploy was off. Both `/health` and `/ready` returned HTTP 200.

- Both demo roles signed in. Anonymous access and unassigned staff actions were refused.
- A cancellation promoted the first waiting attendee and reactivated the capacity alert. Assigned staff confirmed the booking and used the manual PulsePass form in a 390 px mobile browser. Invalid codes and replay were rejected, and the audit timeline retained the check-in and note.
- PulseIQ reflected the cancellation and waitlist conversion. ConflictGuard rejected room and staff overlaps. Hosted checks also covered event edit, archive and restore, session edit and logical deletion of a new empty fixture, assignments, directory filters, mixed CSV import and export, and the dashboard.
- Pre-deploy user, event, session, assignment, registration and history records were retained. The synthetic event was archived. Automatic expiry was tested in isolation. The physical phone-camera results are recorded in the reliability release below.

Render and Neon remained on free tiers. No paid resources were purchased. See the [product walkthrough](PRODUCT.md) for release and camera checks.

## Reliability release

[PR #3](https://github.com/tanyaverma20/SeatPulse/pull/3) passed GitHub Actions and was merged with its commits intact. Render Free deployed `d63e261` on December 9, 2026. Auto-Deploy remained off. The release required no schema changes.

- Hosted checks passed for `/health`, `/ready`, both roles and staff scoping, SmartQueue promotion and capacity alert reactivation, PulsePass software QR decoding with a simulated camera, PulseIQ trends and conversion metrics, and ConflictGuard room and staff overlap rejection.
- Hosted checks also covered event and session management, staff assignment, booking and status changes, registration filters, notes and history, and mixed CSV import and export. Automatic expiry and last-seat concurrency were verified in the regression suite.
- The production Neon comparison retained all 82 existing registrations, 206 audit entries and the other pre-release records. The new synthetic check-in and note were confirmed in Neon and the test event was archived.
- The latest reliability release (PR #3) passed **29 local automated checks**. Axe reported zero tagged violations across 58 audited accessibility states. After batching dashboard queries, dashboard read p95 fell from 238.71 ms to 110.79 ms in the paired local PostgreSQL workload.
- Four authenticated HTTPS dashboard reads succeeded, with a median of 352.4 ms and a range of 291.0–534.4 ms. This was a warm smoke sample.

The candidate reported eight passing physical-camera checks on an iPhone 13 with Safari on the isolated HTTPS preview. The Safari version was unrecorded. Physical Android testing remains open. The preview was suspended after production verification. See the [reliability audit](docs/reliability-audit.md) for evidence and limitations.
