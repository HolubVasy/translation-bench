"""Tests in this folder talk to a real PostgreSQL with every migration applied.

They need DATABASE_URL. Without it they are skipped, so the offline unit
run stays offline. CI sets REQUIRE_DB=1 in the job that has a database:
there a missing DATABASE_URL is an error, because a skipped test that
looks like a passed one checks nothing.

Every test runs inside a transaction that is rolled back, so the database
is left as the migrations made it.
"""
import os

import pytest

from src.db_url import to_libpq_url


@pytest.fixture
def conn():
    raw = os.environ.get("DATABASE_URL")
    if not raw:
        if os.environ.get("REQUIRE_DB"):
            pytest.fail("REQUIRE_DB is set and DATABASE_URL is not")
        pytest.skip("DATABASE_URL is not set")
    import psycopg

    connection = psycopg.connect(to_libpq_url(raw))
    try:
        yield connection
    finally:
        connection.rollback()
        connection.close()
