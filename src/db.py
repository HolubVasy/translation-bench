"""Opening the connection: the edge between the application and PostgreSQL.

The repository layer in src/repo never opens a connection. The caller does
it here, once, owns the transaction, and passes the connection down.

A dict is stored as jsonb. That is set on the connection, so a request or a
response travels through the application as a plain dict and nothing above
this module has to know how PostgreSQL wants it wrapped. None stays NULL.
"""
import psycopg
from psycopg.types.json import JsonbDumper

from src.db_url import to_libpq_url


def open_connection(raw_url):
    """Return a connection for DATABASE_URL, with dicts written as jsonb."""
    connection = psycopg.connect(to_libpq_url(raw_url))
    connection.adapters.register_dumper(dict, JsonbDumper)
    return connection
