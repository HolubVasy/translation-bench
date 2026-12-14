"""Revision 0002 on a real database: the rows other tables point at exist."""

REFERENCE_NAMES = {
    "document_formats": {"file", "form"},
    "segment_kinds": {"heading", "image", "list_item", "paragraph", "table"},
    "tool_roles": {"checker", "fixer", "judge", "splitter", "translator"},
    "run_statuses": {"done", "failed", "queued", "running"},
    "session_statuses": {"created", "done", "failed", "running"},
    "payment_statuses": {"created", "failed", "paid"},
    "criteria": {"clean", "completeness", "data", "flow", "meaning", "naturalness"},
}


def test_reference_tables_hold_their_names(conn):
    for table, names in REFERENCE_NAMES.items():
        rows = conn.execute("select name from " + table).fetchall()
        assert {row[0] for row in rows} == names, table


def test_every_run_kind_has_a_run_type(conn):
    orphans = conn.execute(
        "select k.name from run_kinds k"
        " left join run_types t on t.id = k.run_type_id"
        " where t.id is null").fetchall()
    assert orphans == []


def test_english_and_russian_are_languages(conn):
    rows = conn.execute(
        "select code from languages where code in ('en', 'ru')").fetchall()
    assert {row[0] for row in rows} == {"en", "ru"}


def test_database_encoding_is_utf8(conn):
    assert conn.execute("show server_encoding").fetchone()[0] == "UTF8"
