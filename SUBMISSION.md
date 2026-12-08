# Submission — SeatPulse (draft; update after verification)

## Links
- GitHub repository: NOT PUBLISHED
- Live application: NOT DEPLOYED

## Notes for reviewer
The supplied Render blueprint is a demonstration configuration; free service storage may be ephemeral and the service may sleep. Local verification uses Python 3.11+ and `DEMO_MODE=1`. Deployment and browser end-to-end checks are outstanding. No live URL has been verified.

## Demo credentials
| Role | Email | Password |
|---|---|---|
| Organizer | organizer@seatpulse.demo | DemoSeat!2026 |
| Check-in staff | staff@seatpulse.demo | DemoSeat!2026 |

These are intentionally public demo-only credentials, enabled explicitly by DEMO_MODE. Non-demo passwords come from environment variables.

## Stack
| Layer | What | Why |
|---|---|---|
| Frontend | HTML/CSS/JavaScript | Single-origin, no build tool |
| Backend | Python standard library | Small dependency-free API |
| Database | SQLite | Transactional single-instance demo |
| Hosting | Render blueprint (unverified) | Simple container deployment |

## Goal checklist
| # | Goal | Status | Notes |
|---|---|---|---|
|1|Accounts and roles|Partial|Implemented; core authorization tested; browser login flow needs verification|
|2|Events|Partial|Create/edit/archive/restore implemented; some aggregate/alert views include archived events|
|3|Sessions|Partial|CRUD implemented; deletion restricted to empty sessions to retain audit history|
|4|Lifecycle|Done locally|Race, expiry and illegal transition tests pass|
|5|Assignment|Partial|Many-to-many implemented; access scope tested; UI needs verification|
|6|Finding registrations|Partial|Server search/filter/sort/pagination implemented; integration tests pending|
|7|Bulk operations|Partial|Mixed import tested; export browser flow pending|
|8|Dashboard|Partial|Metrics, status/session breakdown and 14-day chart implemented; visual verification pending|
|9|History|Done locally|Append-only records and deletion protection tested|
|10|Alerts|Done locally|Dismiss/cancel/refill behavior tested|

## How much time did you actually spend?
Candidate to enter actual time after reviewing and completing the project. No fabricated time log.

## What would you do next, with another 12 hours?
Durable PostgreSQL hosting, comprehensive browser and API tests, stronger auth and rate limiting, then QR check-in.

## What are you least happy with, and why?
Draft technical assessment: SQLite serializes all API operations, the demo hosting is not durable, and the HTTP server is deliberately minimal. Candidate should replace or expand this with their own verified assessment.
