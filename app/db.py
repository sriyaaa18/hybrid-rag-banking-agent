"""
LESSON 5 - Database helper

Purpose: Opens a pool of connections to Postgres and gives three tiny functions: fetch_all, fetch_one, execute. All SQL must use %s placeholders.
You will learn: psycopg 3, connection pools, SQL injection prevention

TODO: fill this in during Lesson 5.
"""
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import settings

_pool: ConnectionPool | None = None


def get_pool() -> ConnectionPool:
    """Create the connection pool the first time it's needed, then reuse it."""
    global _pool
    if _pool is None:
        _pool = ConnectionPool(settings.database_url, min_size=1, max_size=5, open=True)
    return _pool

def close_pool() -> None:
    """Close all connections (on server shutdown). The next get_pool() call starts fresh."""
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None

def fetch_all(sql: str, params: tuple = ()) -> list[dict]:
    """Run a SELECT and return every row as a dict."""
    with get_pool().connection() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def fetch_one(sql: str, params: tuple = ()) -> dict | None:
    """Run a SELECT and return the first row, or None if there are no rows."""
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def execute(sql: str, params: tuple = ()) -> None:
    """Run an INSERT / UPDATE / DELETE."""
    with get_pool().connection() as conn:
        conn.execute(sql, params)