import pytest

from src.db_url import DatabaseUrlError, to_libpq_url
from tools.check_schema import compare, expected_for, load_expected


def test_compare_is_empty_when_counts_match():
    assert compare({"tables": 31, "foreign_keys": 45},
                   {"tables": 31, "foreign_keys": 45}) == []


def test_compare_names_each_count_that_differs():
    problems = compare({"tables": 32, "foreign_keys": 45},
                       {"tables": 31, "foreign_keys": 45})
    assert problems == ["tables: expected 31, got 32"]


def test_base_expects_an_empty_schema():
    assert expected_for("base", {"tables": 31, "foreign_keys": 45}) == {
        "tables": 0, "foreign_keys": 0}
    assert expected_for("head", {"tables": 31, "foreign_keys": 45}) == {
        "tables": 31, "foreign_keys": 45}


def test_counts_file_loads_as_integers():
    counts = load_expected()
    assert set(counts) == {"tables", "foreign_keys"}
    assert all(isinstance(n, int) and n > 0 for n in counts.values())


def test_libpq_url_drops_the_driver():
    assert to_libpq_url("postgresql+psycopg://u@h:5432/d") == "postgresql://u@h:5432/d"
    assert to_libpq_url("postgresql://u@h/d") == "postgresql://u@h/d"
    assert to_libpq_url("postgres://u@h/d") == "postgresql://u@h/d"


def test_libpq_url_refuses_another_driver_without_echoing_the_password():
    with pytest.raises(DatabaseUrlError) as err:
        to_libpq_url("postgresql+asyncpg://user:secret@host/db")
    assert "secret" not in str(err.value)
