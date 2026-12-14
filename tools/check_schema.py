"""Compare the live schema with migrations/schema_counts.yaml.

Usage:
    python -m tools.check_schema head    after `alembic upgrade head`
    python -m tools.check_schema base    after `alembic downgrade base`

`head` expects the counts written in migrations/schema_counts.yaml.
`base` expects nothing at all: a downgrade that leaves a table behind
cannot be repeated on the VPS.

The connection string is DATABASE_URL. Exit code 0 when the counts match,
1 when they do not, with one line per difference.
"""
import os
import sys
from pathlib import Path

import yaml

from src.db_url import to_libpq_url

COUNTS_PATH = Path(__file__).resolve().parents[1] / "migrations" / "schema_counts.yaml"

COUNT_QUERIES = {
    "tables": (
        "select count(*) from information_schema.tables"
        " where table_schema = 'public'"
        " and table_name <> 'alembic_version'"
    ),
    "foreign_keys": (
        "select count(*) from information_schema.table_constraints"
        " where constraint_schema = 'public'"
        " and constraint_type = 'FOREIGN KEY'"
    ),
}

STATES = ("head", "base")


def load_expected(path=COUNTS_PATH):
    """Return the counts a database at head must have."""
    counts = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return {name: int(counts[name]) for name in COUNT_QUERIES}


def expected_for(state, head_counts):
    """Return the counts for one state: the file for head, zeros for base."""
    if state == "base":
        return {name: 0 for name in head_counts}
    return dict(head_counts)


def count_schema(conn):
    """Return what the database holds now, one number per query."""
    return {
        name: conn.execute(query).fetchone()[0]
        for name, query in COUNT_QUERIES.items()
    }


def compare(counted, expected):
    """Return one problem line per count that differs, empty when equal."""
    return [
        "%s: expected %d, got %d" % (name, expected[name], counted[name])
        for name in sorted(expected)
        if counted[name] != expected[name]
    ]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or argv[0] not in STATES:
        print("usage: python -m tools.check_schema head|base")
        return 2
    import psycopg

    expected = expected_for(argv[0], load_expected())
    with psycopg.connect(to_libpq_url(os.environ.get("DATABASE_URL"))) as conn:
        counted = count_schema(conn)
    print("schema at %s: %s" % (argv[0], counted))
    problems = compare(counted, expected)
    for problem in problems:
        print("schema at %s does not match: %s" % (argv[0], problem))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
