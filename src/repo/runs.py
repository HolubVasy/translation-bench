"""Runs: one call of one tool, with what was sent and what came back."""
from src.repo.rows import fetch_all, fetch_one, run_many


def insert_run(conn, session_id, tool_id, role_id, prompt_id, input_run_id,
               run_kind_id, round_number, status_id, request, started_at):
    """Store a run with its request, before anything is sent. Return the row."""
    return fetch_one(
        conn,
        "insert into runs (session_id, tool_id, role_id, prompt_id,"
        " input_run_id, run_kind_id, round, status_id, request, started_at)"
        " values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) returning *",
        (session_id, tool_id, role_id, prompt_id, input_run_id, run_kind_id,
         round_number, status_id, request, started_at))


def find_run(conn, run_id):
    """Return the run with this id, or None."""
    return fetch_one(conn, "select * from runs where id = %s", (run_id,))


def store_run_response(conn, run_id, response, tokens_in, tokens_out,
                       cost_usd, latency_ms, finished_at):
    """Write what came back for a run, as it came. Return the row.

    Returns None when the run is unknown or already has an answer: an
    answer is never overwritten, a repeat is a new run.
    """
    return fetch_one(
        conn,
        "update runs set response = %s, tokens_in = %s, tokens_out = %s,"
        " cost_usd = %s, latency_ms = %s, finished_at = %s"
        " where id = %s and finished_at is null returning *",
        (response, tokens_in, tokens_out, cost_usd, latency_ms, finished_at,
         run_id))


def update_run_status(conn, run_id, status_id):
    """Write the status of a run, return the row, or None if unknown."""
    return fetch_one(
        conn,
        "update runs set status_id = %s where id = %s returning *",
        (status_id, run_id))


def list_session_runs(conn, session_id):
    """Return the runs of a session, oldest first."""
    return fetch_all(
        conn,
        "select * from runs where session_id = %s order by created_at, id",
        (session_id,))


def sum_session_cost(conn, session_id):
    """Return one row: cost_usd, the sum over the runs of a session."""
    return fetch_one(
        conn,
        "select coalesce(sum(cost_usd), 0) as cost_usd"
        " from runs where session_id = %s",
        (session_id,))


def insert_run_outputs(conn, run_id, outputs):
    """Store what a run returned per segment, return how many were written.

    Each output is a dict with segment_id and content.
    """
    return run_many(
        conn,
        "insert into run_outputs (run_id, segment_id, content)"
        " values (%s, %s, %s)",
        [(run_id, out["segment_id"], out["content"]) for out in outputs])


def list_run_outputs(conn, run_id):
    """Return the outputs of a run in the reading order of the segments."""
    return fetch_all(
        conn,
        "select o.*, s.struct_code, s.position from run_outputs o"
        " join segments s on s.id = o.segment_id"
        " where o.run_id = %s order by s.position",
        (run_id,))
