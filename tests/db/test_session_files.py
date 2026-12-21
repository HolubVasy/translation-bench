"""Revision 0004 on a real database: the files of a session, kept whole."""
import hashlib

import psycopg
import pytest

from src.repo import documents, people, reference, sessions, tools

INSERT = ("insert into session_files"
          " (session_id, file_name, version, file_bytes, size_bytes, sha256)"
          " values (%s, %s, %s, %s, %s, %s) returning id")

# Not valid UTF-8 and with a zero byte: a file is stored as bytes, not text.
RAW = b'{"id": "S1-p1"}\n\x00\xff\xfe'


def ref(conn, table, name):
    return reference.find_reference(conn, table, name)["id"]


def add_session(conn, email="a@example.com"):
    """A person, a document, a cut and a session on it. Return the session id."""
    user = people.insert_user(conn, email)
    document = documents.insert_document(
        conn, user["id"], ref(conn, "document_formats", "file"), "paper.docx",
        "application/octet-stream", b"x", 1, "sha-1", 40)
    vendor = tools.find_vendor_by_name(conn, "some-lab") or tools.insert_vendor(
        conn, ref(conn, "vendor_kinds", "script"), "some-lab", "")
    tool = tools.find_tool(conn, vendor["id"], "splitter", "1", "") or (
        tools.insert_tool(conn, vendor["id"], "splitter", "1", "", 0, 0))
    cut = documents.insert_segmentation(conn, document["id"], tool["id"], 1)
    session = sessions.insert_session(
        conn, user["id"], cut["id"],
        reference.find_language(conn, "en")["id"],
        reference.find_language(conn, "ru")["id"],
        ref(conn, "session_statuses", "created"))
    return session["id"]


def add_file(conn, session_id, file_name, version, data=RAW):
    return conn.execute(INSERT, (
        session_id, file_name, version, data, len(data),
        hashlib.sha256(data).hexdigest())).fetchone()[0]


def test_a_file_comes_back_byte_for_byte(conn):
    session_id = add_session(conn)
    file_id = add_file(conn, session_id, "translations/M2.json", 1)
    stored = conn.execute(
        "select file_bytes, size_bytes, sha256 from session_files where id = %s",
        (file_id,)).fetchone()
    assert bytes(stored[0]) == RAW
    assert stored[1] == len(RAW)
    assert stored[2] == hashlib.sha256(RAW).hexdigest()


def test_a_changed_file_is_a_new_version_and_the_old_one_stays(conn):
    session_id = add_session(conn)
    add_file(conn, session_id, "logs/requests.jsonl", 1, b"one\n")
    add_file(conn, session_id, "logs/requests.jsonl", 2, b"one\ntwo\n")
    rows = conn.execute(
        "select version, file_bytes from session_files"
        " where session_id = %s order by version", (session_id,)).fetchall()
    assert [(row[0], bytes(row[1])) for row in rows] == [
        (1, b"one\n"), (2, b"one\ntwo\n")]


def test_one_version_of_a_file_is_stored_once(conn):
    session_id = add_session(conn)
    add_file(conn, session_id, "segments/paper.json", 1)
    with pytest.raises(psycopg.errors.UniqueViolation):
        add_file(conn, session_id, "segments/paper.json", 1)


def test_two_sessions_may_hold_a_file_of_the_same_name(conn):
    first = add_session(conn, "a@example.com")
    second = add_session(conn, "b@example.com")
    add_file(conn, first, "segments/paper.json", 1)
    add_file(conn, second, "segments/paper.json", 1)
    count = conn.execute("select count(*) from session_files").fetchone()[0]
    assert count == 2


def test_a_version_starts_at_one(conn):
    session_id = add_session(conn)
    with pytest.raises(psycopg.errors.CheckViolation):
        add_file(conn, session_id, "segments/paper.json", 0)


def test_a_file_needs_a_name(conn):
    session_id = add_session(conn)
    with pytest.raises(psycopg.errors.CheckViolation):
        add_file(conn, session_id, "", 1)


def test_an_empty_file_is_still_a_file(conn):
    session_id = add_session(conn)
    file_id = add_file(conn, session_id, "logs/empty.log", 1, b"")
    size = conn.execute(
        "select size_bytes from session_files where id = %s",
        (file_id,)).fetchone()[0]
    assert size == 0


def test_the_files_go_with_their_session(conn):
    session_id = add_session(conn)
    add_file(conn, session_id, "segments/paper.json", 1)
    conn.execute("delete from sessions where id = %s", (session_id,))
    left = conn.execute("select count(*) from session_files").fetchone()[0]
    assert left == 0
