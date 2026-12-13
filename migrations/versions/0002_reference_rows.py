"""Reference rows: every enumeration the schema points at.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-13

0001 built the tables and left them empty, so the schema could not be used:
a session needs a status, a run needs a kind, a score needs a criterion, and
each of those is a row, not a string. This revision puts those rows in.

The values are the ones the wiki page "Translator interview diagrams" lists,
the six criteria of skills/judge.md, the flag types the judge prompt already
returns, and the ISO 639-1 language list. The SQL lives beside this file for
the same reason 0001 does: it is read and counted by a person, against the
owner's draw.io file and the wiki page.
"""
from pathlib import Path

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

SQL_DIR = Path(__file__).resolve().parents[1] / "sql"


def read_sql(name):
    """Return the text of one statement file next to this revision."""
    return (SQL_DIR / name).read_text(encoding="utf-8")


def upgrade():
    op.execute(read_sql("0002_reference_rows.up.sql"))


def downgrade():
    op.execute(read_sql("0002_reference_rows.down.sql"))
