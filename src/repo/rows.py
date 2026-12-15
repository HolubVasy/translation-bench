"""The three ways a statement is sent. Every repository function ends in one."""
from psycopg.rows import dict_row


def fetch_one(conn, query, params=()):
    """Run one statement, return its first row as a dict, or None."""
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(query, params)
        return cursor.fetchone()


def fetch_all(conn, query, params=()):
    """Run one statement, return every row as a dict, in the order given."""
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(query, params)
        return cursor.fetchall()


def run_many(conn, query, params_list):
    """Run one statement once per parameter set, return the rows written."""
    with conn.cursor() as cursor:
        cursor.executemany(query, params_list)
        return cursor.rowcount
