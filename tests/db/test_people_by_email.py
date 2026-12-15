"""Revision 0003 on a real database: a person is an email address."""
from datetime import datetime, timedelta, timezone

import psycopg
import pytest

LATER = datetime.now(timezone.utc) + timedelta(minutes=15)


def add_user(conn, email, google_sub=None):
    return conn.execute(
        "insert into users (email, google_sub) values (%s, %s) returning id",
        (email, google_sub)).fetchone()[0]


def test_a_person_needs_only_an_email(conn):
    first = add_user(conn, "a@example.com")
    second = add_user(conn, "b@example.com")
    assert first != second


def test_one_email_is_one_person_whatever_the_case(conn):
    add_user(conn, "Reader@Example.com")
    with pytest.raises(psycopg.errors.UniqueViolation):
        add_user(conn, "reader@example.COM")


def test_the_email_is_kept_as_typed(conn):
    user_id = add_user(conn, "Reader@Example.com")
    stored = conn.execute(
        "select email from users where id = %s", (user_id,)).fetchone()[0]
    assert stored == "Reader@Example.com"


def test_google_sub_is_still_unique_when_present(conn):
    add_user(conn, "a@example.com", "google-1")
    with pytest.raises(psycopg.errors.UniqueViolation):
        add_user(conn, "b@example.com", "google-1")


def test_a_code_hash_is_stored_once(conn):
    user_id = add_user(conn, "a@example.com")
    insert = "insert into login_codes (user_id, code_hash, expires_at) values (%s, %s, %s)"
    conn.execute(insert, (user_id, "hash-1", LATER))
    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute(insert, (user_id, "hash-1", LATER))


def test_a_new_code_is_unused_and_goes_with_its_person(conn):
    user_id = add_user(conn, "a@example.com")
    conn.execute(
        "insert into login_codes (user_id, code_hash, expires_at) values (%s, %s, %s)",
        (user_id, "hash-1", LATER))
    used_at = conn.execute(
        "select used_at from login_codes where code_hash = 'hash-1'").fetchone()[0]
    assert used_at is None
    conn.execute("delete from users where id = %s", (user_id,))
    left = conn.execute("select count(*) from login_codes").fetchone()[0]
    assert left == 0
