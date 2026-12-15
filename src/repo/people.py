"""People and their sign-in codes."""
from src.repo.rows import fetch_one


def insert_user(conn, email):
    """Store a person known by an email address, return the row."""
    return fetch_one(
        conn,
        "insert into users (email) values (%s) returning *",
        (email,))


def find_user(conn, user_id):
    """Return the person with this id, or None."""
    return fetch_one(conn, "select * from users where id = %s", (user_id,))


def find_user_by_email(conn, email):
    """Return the person with this email, whatever its letter case, or None."""
    return fetch_one(
        conn,
        "select * from users where lower(email) = lower(%s)",
        (email,))


def insert_login_code(conn, user_id, code_hash, expires_at):
    """Store the hash and the life of one sign-in code, return the row."""
    return fetch_one(
        conn,
        "insert into login_codes (user_id, code_hash, expires_at)"
        " values (%s, %s, %s) returning *",
        (user_id, code_hash, expires_at))


def find_login_code(conn, code_hash):
    """Return the sign-in code with this hash, or None."""
    return fetch_one(
        conn,
        "select * from login_codes where code_hash = %s",
        (code_hash,))


def mark_login_code_used(conn, login_code_id, used_at):
    """Write the moment a code was used, return the row.

    Returns None when the code is unknown or was used before. The check and
    the write are one statement, so two requests with the same code cannot
    both get a row.
    """
    return fetch_one(
        conn,
        "update login_codes set used_at = %s"
        " where id = %s and used_at is null returning *",
        (used_at, login_code_id))
