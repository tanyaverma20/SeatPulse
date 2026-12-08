# Submission — SeatPulse

## Links (candidate must complete)
- GitHub repository: NOT PUBLISHED
- Live application: NOT DEPLOYED

## Notes for reviewer
All ten required goals are implemented locally. Eight automated tests passed, including an HTTP acceptance workflow covering all ten goals and database persistence across a server restart. Direct browser navigation was blocked in the assistant environment, so the optional Chromium workflow and hosted deployment are not yet verified. The Render free fallback may sleep and may lose data if its filesystem is replaced; the Docker Compose alternative uses a named volume on a persistent single host. Free-tier eligibility and public HTTPS must be verified before submitting. Use synthetic data only.

## Demo credentials
| Role | Email | Password |
|---|---|---|
| Organizer | organizer@seatpulse.demo | DemoSeat!2026 |
| Check-in staff | staff@seatpulse.demo | DemoSeat!2026 |

These intentionally public credentials are available only when DEMO_MODE=1 is explicitly enabled. Non-demo passwords come from environment variables.

## Stack
| Layer | What | Why |
|---|---|---|
| Frontend | HTML/CSS/JavaScript | Single-origin, no build tool |
| Backend | Python standard library | Small dependency-free API |
| Database | SQLite | Transactional single-instance demo |
| Hosting | Docker Compose or Render configuration (not deployed) | Simple deployment; persistence requires suitable storage |
| Testing | unittest, HTTP acceptance, optional Playwright | Business invariants and UI workflow |

## Goal checklist
| # | Goal | Status | Evidence |
|---|---|---|---|
|1|Accounts and roles|Implemented; local API verified|Login, session cookie, staff mutation denied, logout|
|2|Events|Implemented; local API verified|Create/edit/archive/restore and default hiding|
|3|Sessions|Implemented; local API verified|Creation and logical deletion preserving history; edit and capacity validation tested|
|4|Lifecycle|Implemented; local API verified|Race, expiry, illegal transitions, capacity and cancellation|
|5|Assignment|Implemented; local API verified|Assign/remove and staff scope|
|6|Finding registrations|Implemented; local API verified|Search/filter/sort/pagination and total|
|7|Bulk operations|Implemented; local API verified|Mixed CSV, duplicate, capacity rejection and export|
|8|Dashboard|Implemented; local API verified|14-day series, active-event metrics, status breakdown|
|9|History|Implemented; local API verified|Timeline, notes, immutable triggers and deletion retention|
|10|Alerts|Implemented; local API verified|Dismiss, free seat and refill; archived alerts excluded|

Browser and live deployment verification remain pending for the entire application. See `RUN.md` and CI workflow.

## How much time did you actually spend?
Candidate must enter actual time after reviewing, testing and deploying. No personal time has been fabricated.

## What would you do next, with another 12 hours?
Draft for review: verify durable public hosting, use a production HTTP server, add authentication rate limiting, broaden browser coverage, then consider QR check-in.

## What are you least happy with, and why?
Draft for review: SQLite serializes API transactions, the free Render fallback is not durable, and the minimal HTTP server is not designed for large public traffic. The candidate should replace or expand this with their own verified assessment.
