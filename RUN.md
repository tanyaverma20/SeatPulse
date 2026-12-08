# SeatPulse — Every seat counts

A dependency-free Python 3.11+ web application with SQLite and a responsive vanilla JavaScript interface. See the original README.md for the employer's unchanged assignment.

## Run locally

Linux/macOS: `DEMO_MODE=1 python app.py`

Windows PowerShell: `$env:DEMO_MODE='1'; python app.py`

Open http://localhost:8000. Demo organizer: `organizer@seatpulse.demo`; demo staff: `staff@seatpulse.demo`; both use `DemoSeat!2026` in explicit demo mode only. This is intentionally public demo access; never use real attendee information. For non-demo use set `ORGANIZER_PASSWORD` and `STAFF_PASSWORD` before first startup. Existing passwords are not reset on restart. Set `HOLD_MINUTES` to adjust the holding window (default 30 minutes).

## Verify

`python -m unittest -v`

Try the seeded full FinTech session: dismiss its alert, cancel a Reserved attendee, reserve a different email, then inspect Alerts. Sign in as staff and confirm/check in a registration. Remove a staff assignment as organizer, then verify that staff no longer has access. Upload sample-attendees.csv into AI in Enterprise to see independent row results.

## Browser and CI verification

The HTTP acceptance suite runs with `python -m unittest -v` (seven tests, including a multi-step HTTP workflow). For optional real Chromium checks, install Playwright with `python -m pip install playwright`, run `python -m playwright install chromium`, then `python browser_check.py`. The GitHub Actions workflow runs both suites on push. Direct browser navigation in the assistant environment was blocked; run this on your machine and inspect both roles before claiming a browser pass.

## Persistent Docker option

On a single host with Docker Compose: `docker compose up -d --build`. The named volume `seatpulse-data` retains `/app/data/seatpulse.db` across container restarts and replacements; do not run `docker compose down -v` unless you intend to erase demo data. The published port is bound to loopback; use a TLS reverse proxy on a public host and set `SECURE_COOKIE=1`. Use only a verified free host with persistent storage if following the employer's free-tier requirement. This configuration is supplied but not executed in the assistant environment. The HTTP suite verifies persistence across a Python server restart using the same DB file, not a Docker volume restart.

## Deployment

A Dockerfile and Render blueprint are included as a free-tier demonstration route. Push the repository to GitHub, create a Render Blueprint from it, and set the environment values in render.yaml. The free web service may sleep and its filesystem is ephemeral: database changes can disappear on restarts or redeploys. The seeded demo returns on a fresh disk. This is NOT durable production hosting. For durable hosting use a persistent volume on a suitable host or migrate the database to managed PostgreSQL with row locks and database triggers. Set SECURE_COOKIE=1 for HTTPS. Confirm availability and free-tier terms in your hosting account before submission. No live deployment has been performed here.

The code uses a single process and SQLite's write lock. Do not deploy multiple independent replicas against separate databases. The standard-library HTTP server is intended for demonstration, not unrestricted production traffic.

## Review before submission

Read the code, run tests, exercise both roles, verify browser rendering and deployment, document your actual time and prompts, and update SUBMISSION.md with real URLs. Keep subsequent Git commits incremental. Never represent generated work or testing as personal work you did not perform.
