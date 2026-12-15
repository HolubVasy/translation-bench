"""Take a document in: store the file and cut it into segments.

This is business logic. It decides what is stored and under which version,
and it reaches the database only through src/repo. The caller opens the
connection (src/db.py) and commits; nothing here commits or rolls back.

A document may be cut more than once. A new cut is a new row with the next
version, and the older cuts and their segments are left as they are. A new
session works on the latest cut unless a cut is named (choose_cut).

Expected failures come back as data: result["problems"] is a list of
strings, and when it is not empty nothing was written.

Usage from code:
    result = take_in_file(conn, user_id, Path("paper.docx"), settings)
    conn.commit()
"""
import hashlib
import re
from pathlib import Path

from src import convert
from src.repo import documents, reference, tools

SPLITTER_VENDOR = "translation-bench"
SPLITTER_MODEL = "src/convert.py"

# Suffix -> how an uploaded file of that format is handled. docx is the
# first format; a new format is one more entry here.
UPLOAD_FORMATS = {
    ".docx": {
        "mime_type": "application/vnd.openxmlformats-officedocument"
                     ".wordprocessingml.document",
        "read_items": convert.docx_items,
    },
}

# Segment type of src/convert.py -> name in segment_kinds. A heading is
# h1, h2 and so on, see segment_kind_name.
SEGMENT_KIND_NAMES = {
    "p": "paragraph",
    "li": "list_item",
    "table": "table",
    "image": "image",
}
HEADING_TYPE_RE = re.compile(r"h\d+")
HEADING_KIND_NAME = "heading"


# ------------------------------------------------------------------ logic


def segment_kind_name(segment_type):
    """Name in segment_kinds for one segment type of src/convert.py."""
    if HEADING_TYPE_RE.fullmatch(segment_type):
        return HEADING_KIND_NAME
    return SEGMENT_KIND_NAMES[segment_type]


def check_file_name(file_name):
    """Problems of the file name that stop a document before it is read."""
    suffix = Path(file_name).suffix.lower()
    if suffix in UPLOAD_FORMATS:
        return []
    return ["%s: format %s is not accepted, accepted: %s"
            % (file_name, suffix or "(none)", ", ".join(sorted(UPLOAD_FORMATS)))]


def check_segments(file_name, segments):
    """Problems of the cut that stop a document before it is stored."""
    if any(seg["type"] != "image" for seg in segments):
        return []
    return ["%s: no text found in the document" % file_name]


def count_chars(segments):
    """Characters of text in a cut. An image placeholder is not text."""
    return sum(len(seg["text"]) for seg in segments if seg["type"] != "image")


def build_segment_rows(segments, kind_ids):
    """Rows of the segments table for one cut, positions from 1."""
    return [
        {
            "struct_code": seg["id"],
            "segment_kind_id": kind_ids[segment_kind_name(seg["type"])],
            "position": position,
            "content": seg["text"],
        }
        for position, seg in enumerate(segments, start=1)
    ]


def next_version(latest_cut):
    """Version of a new cut, given the latest cut of the document or None."""
    return latest_cut["version"] + 1 if latest_cut else 1


def refuse(problems):
    """The result of a document that was not taken in."""
    return {"problems": problems, "document": None, "segmentation": None}


# --------------------------------------------------------------- database


def load_segment_kind_ids(conn):
    """Name -> id for every segment kind this module can write."""
    names = sorted(set(SEGMENT_KIND_NAMES.values()) | {HEADING_KIND_NAME})
    return {
        name: reference.find_reference(conn, "segment_kinds", name)["id"]
        for name in names
    }


def find_or_add_splitter(conn):
    """The tool row of the converter at its current version.

    A converter with a new VERSION is a new row, so every cut names the
    exact code that made it.
    """
    vendor = tools.find_vendor_by_name(conn, SPLITTER_VENDOR)
    if vendor is None:
        kind = reference.find_reference(conn, "vendor_kinds", "script")
        vendor = tools.insert_vendor(
            conn, kind["id"], SPLITTER_VENDOR, "Our own code")
    tool = tools.find_tool(
        conn, vendor["id"], SPLITTER_MODEL, convert.VERSION, "")
    if tool is None:
        tool = tools.insert_tool(
            conn, vendor["id"], SPLITTER_MODEL, convert.VERSION, "", 0, 0)
    return tool


def store_document(conn, user_id, file_name, file_bytes, char_count):
    """Store an uploaded file as it came, return its row without the bytes."""
    upload_format = UPLOAD_FORMATS[Path(file_name).suffix.lower()]
    file_format = reference.find_reference(conn, "document_formats", "file")
    return documents.insert_document(
        conn, user_id, file_format["id"], file_name,
        upload_format["mime_type"], file_bytes, len(file_bytes),
        hashlib.sha256(file_bytes).hexdigest(), char_count)


def make_cut(conn, document_id, segments):
    """Store a new cut of a document, return its row.

    The version is the latest plus one. Two cuts made at the same moment
    would ask for the same version: the second one fails on the unique key
    of (document_id, version) and nothing of it is kept.
    """
    tool = find_or_add_splitter(conn)
    latest_cut = documents.find_latest_segmentation(conn, document_id)
    cut = documents.insert_segmentation(
        conn, document_id, tool["id"], next_version(latest_cut))
    rows = build_segment_rows(segments, load_segment_kind_ids(conn))
    documents.insert_segments(conn, cut["id"], rows)
    return cut


def choose_cut(conn, document_id, segmentation_id=None):
    """The cut a new session works on: the named one, else the latest.

    Returns None when the document has no cut, or when the named cut does
    not exist or belongs to another document.
    """
    if segmentation_id is None:
        return documents.find_latest_segmentation(conn, document_id)
    cut = documents.find_segmentation(conn, segmentation_id)
    if cut is None or cut["document_id"] != document_id:
        return None
    return cut


def take_in_document(conn, user_id, file_name, file_bytes, segments):
    """Store an uploaded file and its first cut.

    segments is the output of convert.build_segments for this file.
    """
    problems = check_file_name(file_name) + check_segments(file_name, segments)
    if problems:
        return refuse(problems)
    document = store_document(
        conn, user_id, file_name, file_bytes, count_chars(segments))
    cut = make_cut(conn, document["id"], segments)
    return {"problems": [], "document": document, "segmentation": cut}


# ------------------------------------------------------------------- edge


def take_in_file(conn, user_id, path, settings=None):
    """Read a file from disk, cut it and store it with its first cut.

    settings is the `convert` section of config.yaml (convert.load_settings).
    """
    problems = check_file_name(path.name)
    if problems:
        return refuse(problems)
    read_items = UPLOAD_FORMATS[path.suffix.lower()]["read_items"]
    segments = convert.build_segments(read_items(path, settings))
    return take_in_document(
        conn, user_id, path.name, path.read_bytes(), segments)
