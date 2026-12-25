import os
from uuid import uuid4

import psycopg
from psycopg import sql
import pytest
from fastapi.testclient import TestClient

from backend import config
from backend.main import app


@pytest.fixture(scope="session")
def app_environment(tmp_path_factory):
    base = os.environ.get("TEST_DATABASE_URL")
    if not base:
        pytest.skip("Set TEST_DATABASE_URL to run PostgreSQL integration tests.")
    schema = "test_" + uuid4().hex
    with psycopg.connect(base, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
    try:
        dsn = psycopg.conninfo.make_conninfo(base, options=f"-c search_path={schema}")
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(config, "DATABASE_URL", dsn)
            patch.setattr(config, "DATA", tmp_path_factory.mktemp("media"))
            yield
    finally:
        with psycopg.connect(base, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


@pytest.fixture(scope="session")
def client(app_environment):
    with TestClient(app) as c:
        yield c

