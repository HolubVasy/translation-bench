"""Vendors and tools: who and what translates, judges, checks and cuts."""
from src.repo.rows import fetch_one


def insert_vendor(conn, vendor_kind_id, name, description):
    """Store a vendor, return the row."""
    return fetch_one(
        conn,
        "insert into vendors (vendor_kind_id, name, description)"
        " values (%s, %s, %s) returning *",
        (vendor_kind_id, name, description))


def find_vendor_by_name(conn, name):
    """Return the vendor with this name, or None."""
    return fetch_one(conn, "select * from vendors where name = %s", (name,))


def insert_tool(conn, vendor_id, model, version, effort,
                price_in_usd, price_out_usd):
    """Store one version of one tool with its prices, return the row."""
    return fetch_one(
        conn,
        "insert into tools (vendor_id, model, version, effort,"
        " price_in_usd, price_out_usd)"
        " values (%s, %s, %s, %s, %s, %s) returning *",
        (vendor_id, model, version, effort, price_in_usd, price_out_usd))


def find_tool(conn, vendor_id, model, version, effort):
    """Return the tool with exactly this vendor, model, version and effort."""
    return fetch_one(
        conn,
        "select * from tools where vendor_id = %s and model = %s"
        " and version = %s and effort = %s",
        (vendor_id, model, version, effort))
