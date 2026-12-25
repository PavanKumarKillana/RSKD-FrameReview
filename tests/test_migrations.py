from backend import database


def test_migrations_are_idempotent(app_environment):
    database.migrate()
    database.migrate()
    with database.connect() as conn:
        rows = conn.execute("SELECT name FROM schema_migrations ORDER BY name").fetchall()
    assert [r["name"] for r in rows] == ["001_initial.sql"]

