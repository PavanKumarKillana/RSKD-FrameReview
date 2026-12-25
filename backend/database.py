"""Transactional PostgreSQL connections and ordered SQL migrations."""
import hashlib
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from . import config


def connect():
    return psycopg.connect(config.DATABASE_URL, row_factory=dict_row)


def migrate():
    with connect() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(73164021)")
        conn.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
            name TEXT PRIMARY KEY, checksum TEXT NOT NULL,
            applied_at TIMESTAMPTZ NOT NULL DEFAULT now())""")
        for path in sorted(config.MIGRATIONS.glob("[0-9]*.sql")):
            sql = path.read_text(encoding="utf-8-sig")
            checksum = hashlib.sha256(sql.encode()).hexdigest()
            prior = conn.execute("SELECT checksum FROM schema_migrations WHERE name=%s", (path.name,)).fetchone()
            if prior:
                if prior["checksum"] != checksum:
                    raise RuntimeError(f"Applied migration changed: {path.name}")
                continue
            conn.execute(sql)
            conn.execute("INSERT INTO schema_migrations(name,checksum) VALUES (%s,%s)", (path.name, checksum))
        if not list(config.MIGRATIONS.glob("[0-9]*.sql")):
            raise RuntimeError("No database migrations found")

