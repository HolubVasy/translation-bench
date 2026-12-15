"""src/intake.py against a real PostgreSQL: a document, its cuts, its tool."""
import hashlib

from src import convert, intake
from src.repo import documents, people, reference, tools


def write_docx(path, body="The yield was 3.5 g/L."):
    from docx import Document

    doc = Document()
    doc.add_heading("Thermal stability", level=1)
    doc.add_paragraph(body)
    doc.add_paragraph("Heat to 400 C.", style="List Bullet")
    table = doc.add_table(rows=2, cols=2)
    for row, cells in enumerate([("Sample", "Nickel, %"), ("A", "12.5")]):
        for col, text in enumerate(cells):
            table.cell(row, col).text = text
    doc.save(str(path))
    return path


def count_rows(conn, table):
    return conn.execute("select count(*) from " + table).fetchone()[0]


def kind_names(conn, segments):
    names = {}
    for name in ("heading", "paragraph", "list_item", "table", "image"):
        names[reference.find_reference(conn, "segment_kinds", name)["id"]] = name
    return [names[seg["segment_kind_id"]] for seg in segments]


def test_a_file_is_stored_with_its_first_cut(conn, tmp_path):
    user = people.insert_user(conn, "a@example.com")
    path = write_docx(tmp_path / "paper.docx")

    result = intake.take_in_file(conn, user["id"], path)

    assert result["problems"] == []
    document, cut = result["document"], result["segmentation"]
    file_bytes = path.read_bytes()
    assert document["file_name"] == "paper.docx"
    assert document["size_bytes"] == len(file_bytes)
    assert document["sha256"] == hashlib.sha256(file_bytes).hexdigest()
    assert documents.find_document_bytes(conn, document["id"])["file_bytes"] == file_bytes
    assert cut["version"] == 1
    segments = documents.list_segments(conn, cut["id"])
    assert [seg["struct_code"] for seg in segments] == [
        "S1-h", "S1-p1", "S1-li1", "S1-tbl1"]
    assert kind_names(conn, segments) == [
        "heading", "paragraph", "list_item", "table"]
    assert segments[3]["content"] == "Sample | Nickel, %\nA | 12.5"
    assert document["char_count"] == sum(len(seg["content"]) for seg in segments)


def test_the_cut_names_the_converter_and_its_version(conn, tmp_path):
    user = people.insert_user(conn, "a@example.com")
    result = intake.take_in_file(conn, user["id"], write_docx(tmp_path / "paper.docx"))

    vendor = tools.find_vendor_by_name(conn, intake.SPLITTER_VENDOR)
    tool = tools.find_tool(
        conn, vendor["id"], intake.SPLITTER_MODEL, convert.VERSION, "")
    assert result["segmentation"]["tool_id"] == tool["id"]
    kind = reference.find_reference(conn, "vendor_kinds", "script")
    assert vendor["vendor_kind_id"] == kind["id"]


def test_a_second_cut_is_a_new_version_and_the_first_stays(conn, tmp_path):
    user = people.insert_user(conn, "a@example.com")
    result = intake.take_in_file(conn, user["id"], write_docx(tmp_path / "paper.docx"))
    document, first = result["document"], result["segmentation"]
    before = documents.list_segments(conn, first["id"])

    shorter = [{"id": "S1-p1", "section": 1, "type": "p", "text": "One paragraph."}]
    second = intake.make_cut(conn, document["id"], shorter)

    assert second["version"] == 2
    assert second["tool_id"] == first["tool_id"]
    assert documents.list_segments(conn, first["id"]) == before
    assert len(documents.list_segments(conn, second["id"])) == 1
    assert count_rows(conn, "tools") == 1
    assert count_rows(conn, "vendors") == 1


def test_a_new_converter_version_is_a_new_tool(conn, tmp_path, monkeypatch):
    user = people.insert_user(conn, "a@example.com")
    result = intake.take_in_file(conn, user["id"], write_docx(tmp_path / "paper.docx"))
    document, first = result["document"], result["segmentation"]

    monkeypatch.setattr(convert, "VERSION", convert.VERSION + "-next")
    second = intake.make_cut(conn, document["id"], [
        {"id": "S1-p1", "section": 1, "type": "p", "text": "One paragraph."}])

    assert second["tool_id"] != first["tool_id"]
    assert count_rows(conn, "tools") == 2
    assert count_rows(conn, "vendors") == 1


def test_choose_cut_takes_the_latest_unless_one_is_named(conn, tmp_path):
    user = people.insert_user(conn, "a@example.com")
    result = intake.take_in_file(conn, user["id"], write_docx(tmp_path / "paper.docx"))
    document, first = result["document"], result["segmentation"]
    second = intake.make_cut(conn, document["id"], [
        {"id": "S1-p1", "section": 1, "type": "p", "text": "One paragraph."}])

    assert intake.choose_cut(conn, document["id"]) == second
    assert intake.choose_cut(conn, document["id"], first["id"]) == first
    assert intake.choose_cut(conn, document["id"], second["id"]) == second


def test_choose_cut_refuses_a_cut_of_another_document(conn, tmp_path):
    user = people.insert_user(conn, "a@example.com")
    one = intake.take_in_file(conn, user["id"], write_docx(tmp_path / "one.docx"))
    other = intake.take_in_file(
        conn, user["id"], write_docx(tmp_path / "other.docx", "Another text."))

    assert intake.choose_cut(
        conn, one["document"]["id"], other["segmentation"]["id"]) is None
    assert intake.choose_cut(
        conn, one["document"]["id"], one["document"]["id"]) is None


def test_a_refused_file_writes_nothing(conn, tmp_path):
    user = people.insert_user(conn, "a@example.com")
    pdf = tmp_path / "paper.pdf"
    pdf.write_bytes(b"%PDF-1.7")
    from docx import Document

    empty = tmp_path / "empty.docx"
    Document().save(str(empty))

    refused_format = intake.take_in_file(conn, user["id"], pdf)
    refused_empty = intake.take_in_file(conn, user["id"], empty)

    assert refused_format["problems"] == [
        "paper.pdf: format .pdf is not accepted, accepted: .docx"]
    assert refused_empty["problems"] == [
        "empty.docx: no text found in the document"]
    assert refused_format["document"] is None and refused_empty["document"] is None
    for table in ("documents", "segmentations", "segments", "tools", "vendors"):
        assert count_rows(conn, table) == 0
