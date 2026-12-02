from contextlib import contextmanager
import mysql.connector
from mysql.connector import pooling
from flask import current_app

_pool = None


def init_db_pool(app):
    """Initialize the MySQL connection pool for the Flask app."""
    global _pool
    _pool = pooling.MySQLConnectionPool(
        pool_name="cms_pool",
        pool_size=5,
        pool_reset_session=True,
        host=app.config["MYSQL_HOST"],
        port=app.config["MYSQL_PORT"],
        user=app.config["MYSQL_USER"],
        password=app.config["MYSQL_PASSWORD"],
        database=app.config["MYSQL_DATABASE"],
        autocommit=False,
    )


def get_connection():
    """Get a connection from the pool or create a direct connection."""
    global _pool
    if _pool is not None:
        return _pool.get_connection()
    return mysql.connector.connect(
        host=current_app.config["MYSQL_HOST"],
        port=current_app.config["MYSQL_PORT"],
        user=current_app.config["MYSQL_USER"],
        password=current_app.config["MYSQL_PASSWORD"],
        database=current_app.config["MYSQL_DATABASE"],
        autocommit=False,
    )


@contextmanager
def get_db_cursor(dictionary=True, commit=False):
    """Context manager yielding a MySQL cursor with safe commit/rollback and cleanup."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=dictionary)
    try:
        yield cursor
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def fetch_all(query, params=None):
    """Execute a parameterized SELECT query and return all rows."""
    with get_db_cursor(dictionary=True) as cursor:
        cursor.execute(query, params or ())
        return cursor.fetchall()


def fetch_one(query, params=None):
    """Execute a parameterized SELECT query and return a single row."""
    with get_db_cursor(dictionary=True) as cursor:
        cursor.execute(query, params or ())
        return cursor.fetchone()


def execute_query(query, params=None):
    """Execute an INSERT, UPDATE, or DELETE query and return lastrowid."""
    with get_db_cursor(dictionary=True, commit=True) as cursor:
        cursor.execute(query, params or ())
        return cursor.lastrowid
