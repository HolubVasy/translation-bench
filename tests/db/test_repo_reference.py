import pytest

from src.repo import reference


def test_every_listed_reference_table_answers(conn):
    for table in reference.REFERENCE_TABLES:
        assert reference.find_reference(conn, table, "no such name") is None, table


def test_the_list_names_every_reference_table_of_the_schema(conn):
    # A reference table is known by its comment column. Two tables carry one
    # and are not looked up by name here: languages are found by code, and
    # vendors are a registry with its own module, src/repo/tools.py.
    rows = conn.execute(
        "select table_name from information_schema.columns"
        " where table_schema = 'public' and column_name = 'comment'"
        " and table_name not in ('languages', 'vendors')").fetchall()
    assert sorted(row[0] for row in rows) == sorted(reference.REFERENCE_TABLES)


def test_find_reference_returns_the_row(conn):
    row = reference.find_reference(conn, "segment_kinds", "table")
    assert row["name"] == "table"
    assert row["id"]


def test_an_unknown_table_is_an_error_and_not_a_query(conn):
    with pytest.raises(KeyError):
        reference.find_reference(conn, "users; drop table users", "x")


def test_find_language_by_code(conn):
    assert reference.find_language(conn, "ru")["code"] == "ru"
    assert reference.find_language(conn, "zz") is None
