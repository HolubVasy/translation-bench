from decimal import Decimal

import psycopg
import pytest

from src.repo import documents, people, reference, tools

FILE_BYTES = b"PK\x03\x04 not a real docx"


def add_tool(conn):
    kind = reference.find_reference(conn, "vendor_kinds", "script")
    vendor = tools.insert_vendor(conn, kind["id"], "translation-bench", "our code")
    return tools.insert_tool(conn, vendor["id"], "src/convert.py", "1", "", 0, 0)


def add_document(conn):
    user = people.insert_user(conn, "a@example.com")
    file_format = reference.find_reference(conn, "document_formats", "file")
    return documents.insert_document(
        conn, user["id"], file_format["id"], "paper.docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        FILE_BYTES, len(FILE_BYTES), "sha-1", 1200)


def test_vendor_and_tool_are_found_after_insert(conn):
    tool = add_tool(conn)
    vendor = tools.find_vendor_by_name(conn, "translation-bench")
    assert vendor["id"] == tool["vendor_id"]
    assert tools.find_tool(conn, vendor["id"], "src/convert.py", "1", "") == tool
    assert tools.find_tool(conn, vendor["id"], "src/convert.py", "2", "") is None
    assert tools.find_vendor_by_name(conn, "nobody") is None


def test_tool_prices_are_stored_as_given(conn):
    kind = reference.find_reference(conn, "vendor_kinds", "llm")
    vendor = tools.insert_vendor(conn, kind["id"], "some-lab", "")
    tool = tools.insert_tool(conn, vendor["id"], "model-x", "2026-12", "high",
                             Decimal("4.000000"), Decimal("20.000000"))
    assert tool["price_in_usd"] == Decimal("4")
    assert tool["price_out_usd"] == Decimal("20")
    assert tool["effort"] == "high"


def test_a_document_row_comes_back_without_its_bytes(conn):
    document = add_document(conn)
    assert "file_bytes" not in document
    assert document["file_name"] == "paper.docx"
    assert document["size_bytes"] == len(FILE_BYTES)
    assert documents.find_document(conn, document["id"]) == document


def test_the_bytes_are_read_when_asked_for(conn):
    document = add_document(conn)
    row = documents.find_document_bytes(conn, document["id"])
    assert bytes(row["file_bytes"]) == FILE_BYTES
    assert documents.find_document_bytes(conn, document["user_id"]) is None


def test_the_latest_cut_is_the_highest_version(conn):
    document = add_document(conn)
    tool = add_tool(conn)
    assert documents.find_latest_segmentation(conn, document["id"]) is None
    first = documents.insert_segmentation(conn, document["id"], tool["id"], 1)
    second = documents.insert_segmentation(conn, document["id"], tool["id"], 2)
    assert documents.find_latest_segmentation(conn, document["id"]) == second
    assert documents.find_segmentation(conn, first["id"]) == first


def test_a_version_of_a_cut_is_never_written_twice(conn):
    document = add_document(conn)
    tool = add_tool(conn)
    documents.insert_segmentation(conn, document["id"], tool["id"], 1)
    with pytest.raises(psycopg.errors.UniqueViolation):
        documents.insert_segmentation(conn, document["id"], tool["id"], 1)


def test_segments_come_back_in_reading_order(conn):
    document = add_document(conn)
    cut = documents.insert_segmentation(conn, document["id"], add_tool(conn)["id"], 1)
    paragraph = reference.find_reference(conn, "segment_kinds", "paragraph")["id"]
    heading = reference.find_reference(conn, "segment_kinds", "heading")["id"]
    written = documents.insert_segments(conn, cut["id"], [
        {"struct_code": "S1-p1", "segment_kind_id": paragraph, "position": 2,
         "content": "The yield was 3.5 g/L."},
        {"struct_code": "S1-h", "segment_kind_id": heading, "position": 1,
         "content": "Thermal stability"},
    ])
    assert written == 2
    stored = documents.list_segments(conn, cut["id"])
    assert [seg["struct_code"] for seg in stored] == ["S1-h", "S1-p1"]
    assert stored[1]["content"] == "The yield was 3.5 g/L."
    assert stored[0]["segment_kind_id"] == heading


def test_a_cut_without_segments_lists_nothing(conn):
    document = add_document(conn)
    cut = documents.insert_segmentation(conn, document["id"], add_tool(conn)["id"], 1)
    assert documents.insert_segments(conn, cut["id"], []) == 0
    assert documents.list_segments(conn, cut["id"]) == []
