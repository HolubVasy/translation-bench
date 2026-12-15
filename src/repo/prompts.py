"""Prompts: every version of every prompt a run was sent with."""
from src.repo.rows import fetch_one


def insert_prompt(conn, role_id, version, text, description):
    """Store one version of the prompt of a role, return the row."""
    return fetch_one(
        conn,
        "insert into prompts (role_id, version, text, description)"
        " values (%s, %s, %s, %s) returning *",
        (role_id, version, text, description))


def find_prompt(conn, role_id, version):
    """Return this version of the prompt of a role, or None."""
    return fetch_one(
        conn,
        "select * from prompts where role_id = %s and version = %s",
        (role_id, version))


def find_latest_prompt(conn, role_id):
    """Return the prompt of a role with the highest version, or None."""
    return fetch_one(
        conn,
        "select * from prompts where role_id = %s"
        " order by version desc limit 1",
        (role_id,))
