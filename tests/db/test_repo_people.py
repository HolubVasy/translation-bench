from datetime import datetime, timedelta, timezone

from src.repo import people

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
LATER = NOW + timedelta(minutes=15)


def test_insert_user_returns_the_stored_row(conn):
    user = people.insert_user(conn, "Reader@Example.com")
    assert user["email"] == "Reader@Example.com"
    assert user["google_sub"] is None
    assert people.find_user(conn, user["id"]) == user


def test_find_user_by_email_ignores_case(conn):
    user = people.insert_user(conn, "Reader@Example.com")
    assert people.find_user_by_email(conn, "reader@example.COM") == user
    assert people.find_user_by_email(conn, "other@example.com") is None


def test_login_code_is_found_by_its_hash(conn):
    user = people.insert_user(conn, "a@example.com")
    code = people.insert_login_code(conn, user["id"], "hash-1", LATER)
    assert code["user_id"] == user["id"]
    assert code["expires_at"] == LATER
    assert code["used_at"] is None
    assert people.find_login_code(conn, "hash-1") == code
    assert people.find_login_code(conn, "hash-2") is None


def test_a_login_code_is_marked_used_only_once(conn):
    user = people.insert_user(conn, "a@example.com")
    code = people.insert_login_code(conn, user["id"], "hash-1", LATER)
    first = people.mark_login_code_used(conn, code["id"], NOW)
    assert first["used_at"] == NOW
    assert people.mark_login_code_used(conn, code["id"], LATER) is None
    assert people.find_login_code(conn, "hash-1")["used_at"] == NOW


def test_marking_an_unknown_code_returns_nothing(conn):
    user = people.insert_user(conn, "a@example.com")
    assert people.mark_login_code_used(conn, user["id"], NOW) is None
