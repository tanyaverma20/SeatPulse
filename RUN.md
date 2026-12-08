# Run SeatPulse

From the directory containing app.py, start Python 3.11 or later. SQLite development requires only the standard library when using DB_PATH. For PostgreSQL install the dependencies in requirements.txt.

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

**SQLite-only Render option.** Publish this repository root, create a Blueprint using render.yaml and open its HTTPS endpoint. The service uses the Dockerfile, platform port and /health. The demo reseeds after a fresh disk. Free Render services cannot attach a persistent disk, and local changes are lost on idle spin-down, restart or redeploy. Free Render Postgres expires after 30 days and would also need an application migration. [Render free hosting](https://render.com/docs/free)

The application uses one database and one server process. The standard-library HTTP server suits a take-home demonstration behind an HTTPS proxy. Production load handling, login throttling and off-host backup recovery require additional work.

## Neon Free staging setup

Use Git branch `feature/postgresql-persistence` and the existing [Neon project](https://console.neon.tech/app/projects/frosty-block-61693305/). Keep the existing Render production service on main. Confirm that the named organization is on Free and has room for a development branch before creating one. Never paste a database URL into chat, commit it, or print the contents of environment files.

1. Install the branch dependencies with `python -m pip install -r requirements.txt`. Authenticate the official Neon CLI with `neon login` and complete the browser authorization.
2. From the repository root run `neon init -y --agent codex --no-config --org-id org-ancient-unit-27886761 --project-id frosty-block-61693305`. This links the project and writes owner connection settings locally. The Python application only needs connection strings. Immediately run `neon checkout feature/postgresql-persistence --create`. Verify the selected development branch in the console, including its expiration setting. A preview intended to last beyond a branch expiration requires retaining that branch within Free limits.
3. In that development branch create an empty database with `neon databases create --project-id frosty-block-61693305 --branch feature/postgresql-persistence --name seatpulse_dev`. Clear any unrelated shell DATABASE_URL first. Run `python setup_neon.py` from the repository root. The helper reads the ignored owner environment file, creates a restricted login and schema, writes the runtime URL exclusively to the ignored .env.runtime file, and seeds the demo. Run it once on a fresh database. Subsequent app starts keep existing data. Restrict both files to your OS account. The setup stops if the runtime file or schema already exists. The app reads .env.runtime for local use when neither DATABASE_URL nor DB_PATH is set.
4. In Render select **New → Web Service**, the existing GitHub repository, branch **feature/postgresql-persistence**, runtime **Docker**, instance type **Free**, and a new service name. Use the repository root, default Dockerfile and health path **/health**. Create the preview as a separate manual Web Service. The checked-in blueprint describes the existing production service.
5. In the preview service's **Environment** settings set **DATABASE_URL** to the *value* from .env.runtime using a private editor and the Render secret field. Set **DEMO_MODE=1**, **SECURE_COOKIE=1** and **HOLD_MINUTES=30**. Save and deploy the preview. Leave the current live service and its environment alone. The remote connection enforces verify-full TLS and channel binding. [Neon secure connections](https://neon.com/docs/connect/connect-securely) · [Render environment settings](https://render.com/docs/configure-environment-variables)
6. Sign in as both demo roles on the new URL. Create a uniquely named reservation, append a note, restart the preview service, sign in again and retrieve the same registration and timeline. This verifies that the deployed service actually uses the remote database. A green /health alone checks the HTTP process. Preserve the existing production deployment until a separate cutover decision.

For a repeatable local PostgreSQL acceptance run, prepare a fresh database named seatpulse_test on a disposable PostgreSQL 16+ instance, create the login seatpulse_app, and apply schema.postgres.sql as owner. Set SEATPULSE_TEST_DATABASE_URL privately to the restricted role's URL for that database and run `python -m unittest -v`. The tests require an empty users table. CI creates its own isolated service. SQLite tests and browser_check.py use temporary files and ignore the caller's DATABASE_URL. For PostgreSQL browser verification, prepare a second empty database named seatpulse_browser_test with the same schema and runtime grants. Set SEATPULSE_BROWSER_DATABASE_URL to its restricted URL before running browser_check.py. The normal application uses SQLite whenever DATABASE_URL and the local runtime file are absent; setting DB_PATH explicitly bypasses the runtime file.

## Existing Neon database cutover

The existing production neondb in Singapore was initialized with the SeatPulse schema and nine demo registrations. Its restricted seatpulse_app URL is in the ignored local .env.runtime file. The separate seatpulse-verification branch contains synthetic test fixtures. Before production cutover, preserve any SQLite records that need to carry over and initialize the existing production database with the checked-in schema and a dedicated runtime role. Keep the owner credential out of Render. The PostgreSQL driver uses the public CA bundle with full hostname verification and requires channel binding.

In the existing Render service, disable automatic deploys before changing main. Under Environment, add DATABASE_URL with the restricted runtime role's complete PostgreSQL URL. Preserve DEMO_MODE=1, SECURE_COOKIE=1 and HOLD_MINUTES=30 for the public demo. Choose Save only until the verified commit is on main, then manually deploy that revision. Create a test reservation and timeline note over HTTPS, restart the service, and fetch the same reservation and note. Record the result before declaring cutover successful. If deployment fails, restore the previous app revision and its corresponding environment settings. [Render environment settings](https://render.com/docs/configure-environment-variables)

## Production verification

On December 8, 2026, both demo roles signed in on Render revision `394359c`. A synthetic reservation and timeline note were written over HTTPS and confirmed directly in production Neon. Both records remained accessible after Render redeployed the same revision as `dep-dcbvp040916s73e7tjdg`. The synthetic hold was cancelled afterward, leaving its audit trail intact.

Render stores the restricted DATABASE_URL in the existing service's Environment settings. For changes to the credential, use Save only, verify the intended revision, then deploy and check that both roles can sign in. The merge used the Render skip tag so the revision could be deployed manually. [Render environment settings](https://render.com/docs/configure-environment-variables)

## SeatPulse Excellence cutover

Render deploy `dep-dcc0kstg1s2s73avatvg` runs `5f462c8`. Auto-Deploy was off. The pre-release logical backup was encrypted for the local Windows account and successfully restored in a temporary PostgreSQL instance. The rollback target is `dep-dcbvp040916s73e7tjdg` at `394359c`. See the [cutover and rollback checklist](PRODUCT.md#deployment-and-rollback).
