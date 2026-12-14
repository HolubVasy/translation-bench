"""Sessions, prompts, runs, findings and scores on a real database."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import psycopg
import pytest

from src.repo import (documents, judgments, people, prompts, reference, runs,
                      sessions, tools)

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
LATER = NOW + timedelta(seconds=40)


def ref(conn, table, name):
    return reference.find_reference(conn, table, name)["id"]


def add_tool(conn, model):
    vendor = tools.find_vendor_by_name(conn, "some-lab") or tools.insert_vendor(
        conn, ref(conn, "vendor_kinds", "llm"), "some-lab", "")
    return tools.insert_tool(conn, vendor["id"], model, "1", "", 2, 10)


def add_session(conn):
    """A person, a document, a cut of two segments and a session on it."""
    user = people.insert_user(conn, "a@example.com")
    document = documents.insert_document(
        conn, user["id"], ref(conn, "document_formats", "file"), "paper.docx",
        "application/octet-stream", b"x", 1, "sha-1", 40)
    cut = documents.insert_segmentation(
        conn, document["id"], add_tool(conn, "splitter")["id"], 1)
    kind = ref(conn, "segment_kinds", "paragraph")
    documents.insert_segments(conn, cut["id"], [
        {"struct_code": "S1-p1", "segment_kind_id": kind, "position": 1,
         "content": "First."},
        {"struct_code": "S1-p2", "segment_kind_id": kind, "position": 2,
         "content": "Second."},
    ])
    session = sessions.insert_session(
        conn, user["id"], cut["id"],
        reference.find_language(conn, "en")["id"],
        reference.find_language(conn, "ru")["id"],
        ref(conn, "session_statuses", "created"))
    return session, documents.list_segments(conn, cut["id"])


def add_run(conn, session, tool, role, kind, request, input_run_id=None):
    return runs.insert_run(
        conn, session["id"], tool["id"], ref(conn, "tool_roles", role), None,
        input_run_id, ref(conn, "run_kinds", kind), 1,
        ref(conn, "run_statuses", "running"), request, NOW)


def test_session_keeps_its_cut_and_takes_a_new_status(conn):
    session, _ = add_session(conn)
    assert sessions.find_session(conn, session["id"]) == session
    running = ref(conn, "session_statuses", "running")
    updated = sessions.update_session_status(conn, session["id"], running)
    assert updated["status_id"] == running
    assert updated["segmentation_id"] == session["segmentation_id"]


def test_the_first_pay_click_is_the_one_kept(conn):
    session, _ = add_session(conn)
    assert sessions.mark_pay_clicked(conn, session["id"], NOW)["pay_clicked_at"] == NOW
    assert sessions.mark_pay_clicked(conn, session["id"], LATER) is None
    assert sessions.find_session(conn, session["id"])["pay_clicked_at"] == NOW


def test_the_first_opening_of_the_report_is_the_one_kept(conn):
    session, _ = add_session(conn)
    assert sessions.mark_report_opened(conn, session["id"], NOW)["report_opened_at"] == NOW
    assert sessions.mark_report_opened(conn, session["id"], LATER) is None


def test_session_tools_come_back_by_blind_code(conn):
    session, _ = add_session(conn)
    translator = ref(conn, "tool_roles", "translator")
    sessions.insert_session_tool(conn, session["id"], add_tool(conn, "b")["id"], translator, "M2")
    sessions.insert_session_tool(conn, session["id"], add_tool(conn, "a")["id"], translator, "M1")
    listed = sessions.list_session_tools(conn, session["id"])
    assert [row["blind_code"] for row in listed] == ["M1", "M2"]


def test_a_blind_code_is_used_once_in_a_session(conn):
    session, _ = add_session(conn)
    translator = ref(conn, "tool_roles", "translator")
    sessions.insert_session_tool(conn, session["id"], add_tool(conn, "a")["id"], translator, "M1")
    with pytest.raises(psycopg.errors.UniqueViolation):
        sessions.insert_session_tool(conn, session["id"], add_tool(conn, "b")["id"], translator, "M1")


def test_session_criteria_come_back_with_names(conn):
    session, _ = add_session(conn)
    for name in ("meaning", "data"):
        sessions.insert_session_criterion(conn, session["id"], ref(conn, "criteria", name))
    listed = sessions.list_session_criteria(conn, session["id"])
    assert [row["name"] for row in listed] == ["data", "meaning"]


def test_the_latest_prompt_is_the_highest_version(conn):
    judge = ref(conn, "tool_roles", "judge")
    assert prompts.find_latest_prompt(conn, judge) is None
    first = prompts.insert_prompt(conn, judge, 1, "Judge this.", "")
    second = prompts.insert_prompt(conn, judge, 2, "Judge this well.", "tighter")
    assert prompts.find_latest_prompt(conn, judge) == second
    assert prompts.find_prompt(conn, judge, 1) == first
    assert prompts.find_prompt(conn, judge, 3) is None


def test_a_run_holds_its_request_before_any_answer(conn):
    session, _ = add_session(conn)
    request = {"model": "x", "messages": [{"role": "user", "content": "Hi"}]}
    run = add_run(conn, session, add_tool(conn, "m"), "translator", "translate", request)
    stored = runs.find_run(conn, run["id"])
    assert stored["request"] == request
    assert stored["response"] is None
    assert stored["finished_at"] is None
    assert stored["started_at"] == NOW


def test_a_run_without_a_request_stores_null_and_not_json_null(conn):
    session, _ = add_session(conn)
    run = add_run(conn, session, add_tool(conn, "m"), "checker", "check", None)
    is_null = conn.execute(
        "select request is null from runs where id = %s", (run["id"],)).fetchone()[0]
    assert is_null is True


def test_an_answer_is_written_once_and_never_overwritten(conn):
    session, _ = add_session(conn)
    run = add_run(conn, session, add_tool(conn, "m"), "translator", "translate", {"a": 1})
    answer = {"raw": "not even json"}
    stored = runs.store_run_response(
        conn, run["id"], answer, 120, 340, Decimal("0.012345"), 4100, LATER)
    assert stored["response"] == answer
    assert stored["cost_usd"] == Decimal("0.012345")
    assert stored["finished_at"] == LATER
    again = runs.store_run_response(
        conn, run["id"], {"raw": "second"}, 1, 1, Decimal("9"), 1, LATER)
    assert again is None
    assert runs.find_run(conn, run["id"])["response"] == answer


def test_the_status_of_a_run_is_written_apart_from_its_answer(conn):
    session, _ = add_session(conn)
    run = add_run(conn, session, add_tool(conn, "m"), "translator", "translate", {"a": 1})
    failed = ref(conn, "run_statuses", "failed")
    assert runs.update_run_status(conn, run["id"], failed)["status_id"] == failed
    assert runs.find_run(conn, run["id"])["response"] is None


def test_the_cost_of_a_session_is_the_sum_over_its_runs(conn):
    session, _ = add_session(conn)
    assert runs.sum_session_cost(conn, session["id"]) == {"cost_usd": Decimal("0")}
    tool = add_tool(conn, "m")
    for cost in ("0.100000", "0.250000"):
        run = add_run(conn, session, tool, "translator", "translate", {"a": 1})
        runs.store_run_response(conn, run["id"], {}, 1, 1, Decimal(cost), 1, LATER)
    add_run(conn, session, tool, "translator", "translate", {"a": 1})
    assert runs.sum_session_cost(conn, session["id"]) == {"cost_usd": Decimal("0.350000")}
    assert len(runs.list_session_runs(conn, session["id"])) == 3


def test_outputs_come_back_in_the_reading_order_of_the_segments(conn):
    session, segments = add_session(conn)
    run = add_run(conn, session, add_tool(conn, "m"), "translator", "translate", {"a": 1})
    written = runs.insert_run_outputs(conn, run["id"], [
        {"segment_id": segments[1]["id"], "content": "Vtoroe."},
        {"segment_id": segments[0]["id"], "content": "Pervoe."},
    ])
    assert written == 2
    listed = runs.list_run_outputs(conn, run["id"])
    assert [(row["struct_code"], row["content"]) for row in listed] == [
        ("S1-p1", "Pervoe."), ("S1-p2", "Vtoroe.")]


def test_findings_and_scores_of_a_session_come_back_ordered(conn):
    session, segments = add_session(conn)
    target = add_run(conn, session, add_tool(conn, "m"), "translator", "translate", {"a": 1})
    judge = add_run(conn, session, add_tool(conn, "j"), "judge", "judge", {"b": 2},
                    input_run_id=target["id"])
    detail = {"severity": "major", "quote": "3.5"}
    assert judgments.insert_findings(conn, judge["id"], [
        {"target_run_id": target["id"], "segment_id": segments[1]["id"],
         "kind_id": ref(conn, "finding_kinds", "omission"), "detail": {}},
        {"target_run_id": target["id"], "segment_id": segments[0]["id"],
         "kind_id": ref(conn, "finding_kinds", "number"), "detail": detail},
    ]) == 2
    found = judgments.list_session_findings(conn, session["id"])
    assert [(row["struct_code"], row["kind_name"]) for row in found] == [
        ("S1-p1", "number"), ("S1-p2", "omission")]
    assert found[0]["detail"] == detail
    assert judgments.insert_scores(conn, judge["id"], [
        {"target_run_id": target["id"], "criterion_id": ref(conn, "criteria", "meaning"),
         "score": 9, "rationale": "close"},
        {"target_run_id": target["id"], "criterion_id": ref(conn, "criteria", "data"),
         "score": 4, "rationale": "a number is lost"},
    ]) == 2
    scored = judgments.list_session_scores(conn, session["id"])
    assert [(row["criterion_name"], row["score"]) for row in scored] == [
        ("data", 4), ("meaning", 9)]


def test_another_session_sees_none_of_it(conn):
    session, _ = add_session(conn)
    stranger = "00000000-0000-0000-0000-000000000000"
    assert judgments.list_session_findings(conn, stranger) == []
    assert judgments.list_session_scores(conn, stranger) == []
    assert runs.list_session_runs(conn, stranger) == []
    assert sessions.list_session_tools(conn, stranger) == []
    assert sessions.find_session(conn, stranger) is None
    assert sessions.find_session(conn, session["id"]) is not None
