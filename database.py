"""PostgreSQL transport. SQLite-only development does not require psycopg."""

import os
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl


class InvalidDatabaseValue(Exception):
    pass


class DatabaseUnavailable(Exception):
    pass


class Postgres:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, statement, parameters=()):
        # All application queries are static SQL with qmark bind slots.
        import psycopg

        try:
            return self.connection.execute(statement.replace("?", "%s"), parameters)
        except (psycopg.DataError, psycopg.IntegrityError):
            raise InvalidDatabaseValue("Invalid database value") from None


def connect(url):
    import certifi
    import psycopg
    from psycopg.rows import dict_row

    parsed = urlsplit(url)
    if parsed.scheme not in ("postgres", "postgresql") or not parsed.hostname:
        raise ValueError("DATABASE_URL must be a PostgreSQL URL with a hostname")
    if any(
        key not in {"sslmode", "channel_binding"} for key, _ in parse_qsl(parsed.query)
    ):
        raise ValueError("Unexpected DATABASE_URL option")
    local = parsed.hostname in ("127.0.0.1", "::1", "localhost")
    security = (
        {}
        if local
        else {
            "sslmode": "verify-full",
            "sslrootcert": certifi.where(),
            "channel_binding": "require",
        }
    )
    try:
        return psycopg.connect(
            url,
            row_factory=dict_row,
            connect_timeout=10,
            prepare_threshold=None,
            **security,
        )
    except psycopg.OperationalError:
        raise DatabaseUnavailable(
            "PostgreSQL connection failed; verify the server, role and TLS configuration"
        ) from None


def initialize(url):
    """Run once as schema owner, before starting the less privileged service."""
    with connect(url) as connection:
        connection.execute(
            Path(__file__).with_name("schema.postgres.sql").read_text(encoding="utf-8")
        )


if __name__ == "__main__":
    initialize(os.environ["DATABASE_URL"])
