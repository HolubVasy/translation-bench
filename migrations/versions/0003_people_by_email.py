"""People by email and one-time sign-in codes.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-14

The first version has no Google sign-in. A person is an email address and
signs in through a link sent to it. So users.google_sub stops being
required, an email becomes unique whatever its letter case, and a table
holds the hash and the life of every sign-in link.

The SQL lives beside this file, as in 0001 and 0002, so a person can read
it against the owner's schema.
"""
from pathlib import Path

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

SQL_DIR = Path(__file__).resolve().parents[1] / "sql"


def read_sql(name):
    """Return the text of one statement file next to this revision."""
    return (SQL_DIR / name).read_text(encoding="utf-8")


def upgrade():
    op.execute(read_sql("0003_people_by_email.up.sql"))


def downgrade():
    op.execute(read_sql("0003_people_by_email.down.sql"))
