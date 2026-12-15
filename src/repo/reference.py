"""Reference tables: the rows every enumeration in the schema points at."""
from src.repo.rows import fetch_one

REFERENCE_TABLES = (
    "criteria",
    "document_formats",
    "finding_kinds",
    "payment_provider_kinds",
    "payment_statuses",
    "run_kinds",
    "run_statuses",
    "run_types",
    "segment_kinds",
    "session_statuses",
    "tool_roles",
    "vendor_kinds",
    "vendor_types",
)

# One fixed statement per table, written when the module loads. A table name
# cannot be a query parameter, and it is never taken from a caller's string:
# an unknown table is a KeyError here, not a query.
REFERENCE_QUERIES = {
    table: "select * from " + table + " where name = %s"
    for table in REFERENCE_TABLES
}


def find_reference(conn, table, name):
    """Return the row of one reference table with this name, or None."""
    return fetch_one(conn, REFERENCE_QUERIES[table], (name,))


def find_language(conn, code):
    """Return the language with this ISO 639-1 code, or None."""
    return fetch_one(conn, "select * from languages where code = %s", (code,))
