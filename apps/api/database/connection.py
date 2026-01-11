"""Database connection utilities - PostgreSQL"""
import os
from contextlib import contextmanager
from urllib.parse import urlparse
import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

# Parse DATABASE_URL
DATABASE_URL = os.getenv("DB_URL", "")

if DATABASE_URL:
    parsed = urlparse(DATABASE_URL)
    DB_CONFIG = {
        "host": parsed.hostname,
        "port": parsed.port or 5432,
        "user": parsed.username,
        "password": parsed.password,
        "database": parsed.path[1:],  # Remove leading /
    }
else:
    DB_CONFIG = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", 5432)),
        "user": os.getenv("DB_USER", "postgres"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "mirothinker"),
    }

# Create connection pool
try:
    connection_pool = pool.ThreadedConnectionPool(
        minconn=1,
        maxconn=10,
        **DB_CONFIG
    )
except Exception as e:
    print(f"⚠️  Database connection pool creation failed: {e}")
    connection_pool = None

@contextmanager
def get_db():
    """Get a database connection from the pool"""
    if connection_pool is None:
        raise Exception("Database connection pool not initialized")
    
    conn = connection_pool.getconn()
    try:
        yield conn
    finally:
        connection_pool.putconn(conn)

def get_cursor(conn):
    """Get a dictionary cursor"""
    return conn.cursor(cursor_factory=RealDictCursor)
