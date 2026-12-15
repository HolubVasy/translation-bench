"""Offline tests of the logic in src/intake.py: no database, no files."""
import pytest

from src import convert, intake

KIND_IDS = {
    "heading": "id-heading",
    "paragraph": "id-paragraph",
    "list_item": "id-list-item",
    "table": "id-table",
    "image": "id-image",
}

SEGMENTS = [
    {"id": "S1-h", "section": 1, "type": "h1", "text": "Results"},
    {"id": "S1-p1", "section": 1, "type": "p", "text": "The yield was 3.5 g/L."},
    {"id": "S1-img1", "section": 1, "type": "image", "text": "[IMAGE_1]"},
    {"id": "S1-li1", "section": 1, "type": "li", "text": "Heat to 400 C."},
    {"id": "S1-tbl1", "section": 1, "type": "table", "text": "A | 12.5"},
]


def test_segment_kind_name_maps_every_type_the_converter_writes():
    assert intake.segment_kind_name("p") == "paragraph"
    assert intake.segment_kind_name("li") == "list_item"
    assert intake.segment_kind_name("table") == "table"
    assert intake.segment_kind_name("image") == "image"
    assert intake.segment_kind_name("h1") == "heading"
    assert intake.segment_kind_name("h3") == "heading"
    for _, segment_type in convert.SEGMENT_CODES.values():
        assert intake.segment_kind_name(segment_type) in KIND_IDS


def test_segment_kind_name_fails_loudly_on_an_unknown_type():
    with pytest.raises(KeyError):
        intake.segment_kind_name("footnote")
    with pytest.raises(KeyError):
        intake.segment_kind_name("h")


def test_build_segment_rows_keeps_order_codes_and_text():
    rows = intake.build_segment_rows(SEGMENTS, KIND_IDS)
    assert [row["position"] for row in rows] == [1, 2, 3, 4, 5]
    assert [row["struct_code"] for row in rows] == [
        "S1-h", "S1-p1", "S1-img1", "S1-li1", "S1-tbl1"]
    assert [row["segment_kind_id"] for row in rows] == [
        "id-heading", "id-paragraph", "id-image", "id-list-item", "id-table"]
    assert rows[1]["content"] == "The yield was 3.5 g/L."
    assert intake.build_segment_rows([], KIND_IDS) == []


def test_count_chars_leaves_image_placeholders_out():
    texts = ["Results", "The yield was 3.5 g/L.", "Heat to 400 C.", "A | 12.5"]
    assert intake.count_chars(SEGMENTS) == sum(len(text) for text in texts)
    assert intake.count_chars([]) == 0


def test_next_version_starts_at_one_and_follows_the_latest_cut():
    assert intake.next_version(None) == 1
    assert intake.next_version({"version": 1}) == 2
    assert intake.next_version({"version": 7}) == 8


def test_check_file_name_accepts_docx_and_names_the_refused_file():
    assert intake.check_file_name("paper.docx") == []
    assert intake.check_file_name("PAPER.DOCX") == []
    assert intake.check_file_name("paper.pdf") == [
        "paper.pdf: format .pdf is not accepted, accepted: .docx"]
    assert intake.check_file_name("paper") == [
        "paper: format (none) is not accepted, accepted: .docx"]


def test_check_segments_refuses_a_document_without_text():
    assert intake.check_segments("paper.docx", SEGMENTS) == []
    assert intake.check_segments("paper.docx", []) == [
        "paper.docx: no text found in the document"]
    assert intake.check_segments("paper.docx", [SEGMENTS[2]]) == [
        "paper.docx: no text found in the document"]


def test_refuse_carries_the_problems_and_nothing_stored():
    assert intake.refuse(["x: bad"]) == {
        "problems": ["x: bad"], "document": None, "segmentation": None}
