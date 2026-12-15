"""Sessions: one document, one cut, one set of tools and criteria."""
from src.repo.rows import fetch_all, fetch_one


def insert_session(conn, user_id, segmentation_id, source_language_id,
                   target_language_id, status_id):
    """Store a session on one cut of a document, return the row."""
    return fetch_one(
        conn,
        "insert into sessions (user_id, segmentation_id, source_language_id,"
        " target_language_id, status_id)"
        " values (%s, %s, %s, %s, %s) returning *",
        (user_id, segmentation_id, source_language_id, target_language_id,
         status_id))


def find_session(conn, session_id):
    """Return the session with this id, or None."""
    return fetch_one(conn, "select * from sessions where id = %s", (session_id,))


def update_session_status(conn, session_id, status_id):
    """Write the status of a session, return the row, or None if unknown."""
    return fetch_one(
        conn,
        "update sessions set status_id = %s where id = %s returning *",
        (status_id, session_id))


def mark_report_opened(conn, session_id, opened_at):
    """Write the first moment the report was opened, return the row.

    Returns None when the session is unknown or the moment is already
    written: the first opening is the one that is kept.
    """
    return fetch_one(
        conn,
        "update sessions set report_opened_at = %s"
        " where id = %s and report_opened_at is null returning *",
        (opened_at, session_id))


def mark_pay_clicked(conn, session_id, clicked_at):
    """Write the first moment the pay button was clicked, return the row.

    Returns None when the session is unknown or the moment is already
    written: the first click is the one that is kept.
    """
    return fetch_one(
        conn,
        "update sessions set pay_clicked_at = %s"
        " where id = %s and pay_clicked_at is null returning *",
        (clicked_at, session_id))


def insert_session_tool(conn, session_id, tool_id, role_id, blind_code):
    """Give a tool a role and a blind code in a session, return the row."""
    return fetch_one(
        conn,
        "insert into session_tools (session_id, tool_id, role_id, blind_code)"
        " values (%s, %s, %s, %s) returning *",
        (session_id, tool_id, role_id, blind_code))


def list_session_tools(conn, session_id):
    """Return the tools of a session ordered by blind code."""
    return fetch_all(
        conn,
        "select * from session_tools where session_id = %s"
        " order by blind_code",
        (session_id,))


def insert_session_criterion(conn, session_id, criterion_id):
    """Add a criterion to a session, return the row."""
    return fetch_one(
        conn,
        "insert into session_criteria (session_id, criterion_id)"
        " values (%s, %s) returning *",
        (session_id, criterion_id))


def list_session_criteria(conn, session_id):
    """Return the criteria of a session with their names, by name."""
    return fetch_all(
        conn,
        "select c.* from session_criteria sc"
        " join criteria c on c.id = sc.criterion_id"
        " where sc.session_id = %s order by c.name",
        (session_id,))
