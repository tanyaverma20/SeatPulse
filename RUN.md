# SeatPulse — Every seat counts

A dependency-free Python 3.11+ web application with SQLite and a responsive vanilla JavaScript interface. See the original README.md for the employer's unchanged assignment.

## Run locally

Linux/macOS: `DEMO_MODE=1 python app.py`

Windows PowerShell: `$env:DEMO_MODE='1'; python app.py`

Open http://localhost:8000. Demo organizer: `organizer@seatpulse.demo`; demo staff: `staff@seatpulse.demo`; both use `DemoSeat!2026` in explicit demo mode only. This is intentionally public demo access; never use real attendee information. For non-demo use set `ORGANIZER_PASSWORD` and `STAFF_PASSWORD` before first startup. Existing passwords are not reset on restart. Set `HOLD_MINUTES` to adjust the holding window (default 30 minutes).

## Verify

`python -m unittest -v`

Try the seeded full FinTech session: dismiss its alert, cancel a Reserved attendee, reserve a different email, then inspect Alerts. Sign in as staff and confirm/check in a registration. Remove a staff assignment as organizer, then verify that staff no longer has access. Upload sample-attendees.csv into AI in Enterprise to see independent row results.

## Deployment

A Dockerfile and Render blueprint are included as a free-tier demonstration route. Push the repository to GitHub, create a Render Blueprint from it, and set the environment values in render.yaml. The free web service may sleep and its filesystem is ephemeral: database changes can disappear on restarts or redeploys. The seeded demo returns on a fresh disk. This is NOT durable production hosting. For durable hosting use a persistent volume on a suitable host or migrate the database to managed PostgreSQL with row locks and database triggers. Set SECURE_COOKIE=1 for HTTPS. Confirm availability and free-tier terms in your hosting account before submission. No live deployment has been performed here.

The code uses a single process and SQLite's write lock. Do not deploy multiple independent replicas against separate databases. The standard-library HTTP server is intended for demonstration, not unrestricted production traffic.

## Review before submission

Read the code, run tests, exercise both roles, verify browser rendering and deployment, document your actual time and prompts, and update SUBMISSION.md with real URLs. Keep subsequent Git commits incremental. Never represent generated work or testing as personal work you did not perform.
