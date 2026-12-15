"""Documents, their cuts and the segments of each cut."""
from src.repo.rows import fetch_all, fetch_one, run_many

# The bytes of a file are read only when they are asked for by name, so a
# row of a document can be passed around and logged without its content.
DOCUMENT_COLUMNS = (
    "id, user_id, format_id, file_name, mime_type, size_bytes, sha256,"
    " char_count, created_at"
)


def insert_document(conn, user_id, format_id, file_name, mime_type,
                    file_bytes, size_bytes, sha256, char_count):
    """Store a document with its bytes, return the row without the bytes."""
    return fetch_one(
        conn,
        "insert into documents (user_id, format_id, file_name, mime_type,"
        " file_bytes, size_bytes, sha256, char_count)"
        " values (%s, %s, %s, %s, %s, %s, %s, %s)"
        " returning " + DOCUMENT_COLUMNS,
        (user_id, format_id, file_name, mime_type, file_bytes, size_bytes,
         sha256, char_count))


def find_document(conn, document_id):
    """Return a document without its bytes, or None."""
    return fetch_one(
        conn,
        "select " + DOCUMENT_COLUMNS + " from documents where id = %s",
        (document_id,))


def find_document_bytes(conn, document_id):
    """Return the row holding the bytes of a document, or None."""
    return fetch_one(
        conn,
        "select id, file_bytes from documents where id = %s",
        (document_id,))


def insert_segmentation(conn, document_id, tool_id, version):
    """Store one cut of a document under this version, return the row."""
    return fetch_one(
        conn,
        "insert into segmentations (document_id, tool_id, version)"
        " values (%s, %s, %s) returning *",
        (document_id, tool_id, version))


def find_segmentation(conn, segmentation_id):
    """Return the cut with this id, or None."""
    return fetch_one(
        conn,
        "select * from segmentations where id = %s",
        (segmentation_id,))


def find_latest_segmentation(conn, document_id):
    """Return the cut of a document with the highest version, or None."""
    return fetch_one(
        conn,
        "select * from segmentations where document_id = %s"
        " order by version desc limit 1",
        (document_id,))


def insert_segments(conn, segmentation_id, segments):
    """Store the segments of one cut, return how many were written.

    Each segment is a dict with struct_code, segment_kind_id, position and
    content.
    """
    return run_many(
        conn,
        "insert into segments (segmentation_id, struct_code,"
        " segment_kind_id, position, content)"
        " values (%s, %s, %s, %s, %s)",
        [(segmentation_id, seg["struct_code"], seg["segment_kind_id"],
          seg["position"], seg["content"]) for seg in segments])


def list_segments(conn, segmentation_id):
    """Return the segments of one cut in reading order."""
    return fetch_all(
        conn,
        "select * from segments where segmentation_id = %s"
        " order by position",
        (segmentation_id,))
