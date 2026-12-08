# Run SeatPulse

From the directory containing app.py, start Python 3.11 or later. The application has no third-party runtime dependencies.

```powershell
$env:DEMO_MODE='1'
$env:HOST='127.0.0.1'
python app.py
```

On Linux or macOS use `DEMO_MODE=1 HOST=127.0.0.1 python3 app.py`. Open [the local app](http://127.0.0.1:8000). Credentials and a goal-by-goal review are in [SUBMISSION.md](SUBMISSION.md). The full seeded session contains expiring holds, so inspect the alert within the holding window on a fresh database.

## Configuration

| Variable | Behavior |
|---|---|
| DB_PATH | Defaults to seatpulse.db in the working directory and /app/data/seatpulse.db in Docker. Preserve this file to retain changes. |
| HOLD_MINUTES | Reservation holding window in minutes, default 30. |
| HOST / PORT | Bind address and port. Defaults are 0.0.0.0 and 8000. |
| DEMO_MODE | Set to 1 to enable sample seeding and public demo passwords. |
| ORGANIZER_PASSWORD / STAFF_PASSWORD | Required outside demo mode. On an existing demo database the public passwords are replaced and those users' existing tokens revoked. Other existing passwords are preserved. |
| SECURE_COOKIE | Set to 1 on HTTPS. Leave unset for local HTTP. |

## Verify locally

```sh
python -m unittest -v
python -m pip install playwright
python -m playwright install chromium
python browser_check.py
```

The browser test accepts CHROMIUM_PATH for an existing Chrome/Chromium executable and QA_SCREENSHOTS for a directory of screenshots. Each suite creates its own SQLite file. GitHub Actions runs both suites on push and pull requests. Local checks used Python 3.12.10 and Playwright 1.65.3 with installed Chrome.

## Deploying one instance

Run `docker compose up -d --build` on a Docker host. The named volume stores the database across container replacement. The port binds to loopback. Terminate HTTPS at a reverse proxy, configure SECURE_COOKIE=1, then test sign-in, create a reservation, recreate the container and verify the reservation and history. Deleting the named volume erases the database.

**Free durable route investigated.** Oracle Cloud documents Always Free compute and 200 GB total of eligible boot and block storage in the account's home region. Choose an Always Free eligible shape and image, keep combined storage within the allowance, and keep Docker's data directory on retained storage. A named volume survives replacing the application container. Host or volume deletion still requires a backup. Eligible compute can be unavailable or reclaimed when idle. Capacity, account eligibility, TLS, restore and a public URL have not been verified. [Oracle Always Free documentation](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)

**Free Render demo.** Publish this repository root, create a Blueprint using render.yaml and open its HTTPS endpoint. The service uses the Dockerfile, platform port and /health. The demo reseeds after a fresh disk. Free Render services cannot attach a persistent disk, and local changes are lost on idle spin-down, restart or redeploy. Free Render Postgres expires after 30 days and would also need an application migration. [Render free hosting](https://render.com/docs/free)

The application uses one database and one server process. The standard-library HTTP server suits a take-home demonstration behind an HTTPS proxy. Production load handling, login throttling and off-host backup recovery require additional work.
