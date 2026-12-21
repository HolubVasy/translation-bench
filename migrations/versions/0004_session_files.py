"""Files of a session, kept as they are.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-21

The pipeline still works on files. Until it writes rows of its own, every
file a session produces is stored whole in one table, so a run leaves its
trace in the database from the first client on. Nothing is parsed on the
way in.

The SQL lives beside this file, as in the earlier revisions, so a person
can read it against the owner's schema.
"""
from pathlib import Path

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

SQL_DIR = Path(__file__).resolve().parents[1] / "sql"


def read_sql(name):
    """Return the text of one statement file next to this revision."""
    return (SQL_DIR / name).read_text(encoding="utf-8")


def upgrade():
    op.execute(read_sql("0004_session_files.up.sql"))


def downgrade():
    op.execute(read_sql("0004_session_files.down.sql"))
