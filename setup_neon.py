"""Bootstrap a fresh seatpulse_dev database on the selected Neon development branch."""

import os
import secrets
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from dotenv import dotenv_values
from psycopg import sql
from database import connect

ROOT = Path(__file__).resolve().parent


def provision(owner_url, runtime_file, *, database="seatpulse_dev"):
    # Preserve Neon's endpoint and TLS options when selecting the dedicated database.
    parts = urlsplit(owner_url)
    target = parts._replace(path=f"/{database}")
    password = secrets.token_urlsafe(36)
    host = parts.netloc.rsplit("@", 1)[-1]
    runtime_url = urlunsplit(target._replace(netloc=f"seatpulse_app:{password}@{host}"))
    if runtime_file.exists():
        raise RuntimeError(
            "Runtime environment already exists. Use the existing setup."
        )
    with connect(urlunsplit(target)) as owner:
        if owner.execute("SELECT to_regclass('public.users') AS existing").fetchone()[
            "existing"
        ]:
            raise RuntimeError("Use an empty SeatPulse database")
        owner.execute(
            sql.SQL(
                "CREATE ROLE seatpulse_app LOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB PASSWORD {}"
            ).format(sql.Literal(password))
        )
        owner.execute((ROOT / "schema.postgres.sql").read_text(encoding="utf-8"))
        # Exclusive creation protects an existing credential file. No secret is logged.
        fd = os.open(runtime_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                stream.write("DATABASE_URL=" + runtime_url + "\n")
            owner.commit()
        except BaseException:
            runtime_file.unlink(missing_ok=True)
            raise
    return runtime_url


if __name__ == "__main__":
    env = dotenv_values(ROOT / ".env", interpolate=False)
    owner_url = (
        os.getenv("DATABASE_URL")
        or env.get("DATABASE_URL_UNPOOLED")
        or env.get("DATABASE_URL")
    )
    if not owner_url:
        raise SystemExit(
            "First link the Neon development branch or supply its owner DATABASE_URL"
        )
    runtime_url = provision(owner_url, ROOT / ".env.runtime")
    import app

    app.DATABASE_URL = runtime_url
    os.environ["DEMO_MODE"] = "1"
    app.init()
    print(
        "Initialized seatpulse_dev and seeded demo accounts. Runtime settings are in .env.runtime."
    )
