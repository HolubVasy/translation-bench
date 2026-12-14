"""What a judge or a check said about another run: findings and scores."""
from src.repo.rows import fetch_all, run_many


def insert_findings(conn, judge_run_id, findings):
    """Store the findings of one judging run, return how many were written.

    Each finding is a dict with target_run_id, segment_id, kind_id and
    detail.
    """
    return run_many(
        conn,
        "insert into findings (judge_run_id, target_run_id, segment_id,"
        " kind_id, detail) values (%s, %s, %s, %s, %s)",
        [(judge_run_id, item["target_run_id"], item["segment_id"],
          item["kind_id"], item["detail"]) for item in findings])


def list_session_findings(conn, session_id):
    """Return every finding of a session with its segment and kind.

    Ordered by the run that was judged, then by the position of the
    segment, then by the kind, then by the judging run.
    """
    return fetch_all(
        conn,
        "select f.*, s.struct_code, s.position, k.name as kind_name"
        " from findings f"
        " join runs j on j.id = f.judge_run_id"
        " join segments s on s.id = f.segment_id"
        " join finding_kinds k on k.id = f.kind_id"
        " where j.session_id = %s"
        " order by f.target_run_id, s.position, k.name, f.judge_run_id",
        (session_id,))


def insert_scores(conn, judge_run_id, scores):
    """Store the scores of one judging run, return how many were written.

    Each score is a dict with target_run_id, criterion_id, score and
    rationale.
    """
    return run_many(
        conn,
        "insert into scores (judge_run_id, target_run_id, criterion_id,"
        " score, rationale) values (%s, %s, %s, %s, %s)",
        [(judge_run_id, item["target_run_id"], item["criterion_id"],
          item["score"], item["rationale"]) for item in scores])


def list_session_scores(conn, session_id):
    """Return every score of a session with the name of its criterion.

    Ordered by the run that was judged, then by criterion, then by the
    judging run.
    """
    return fetch_all(
        conn,
        "select sc.*, c.name as criterion_name from scores sc"
        " join runs j on j.id = sc.judge_run_id"
        " join criteria c on c.id = sc.criterion_id"
        " where j.session_id = %s"
        " order by sc.target_run_id, c.name, sc.judge_run_id",
        (session_id,))
