"""SQLite setup. Set WW_DATA_DIR to keep data somewhere else (tests do this)."""
import os, sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.getenv("WW_DATA_DIR", ROOT))
DB_PATH = DATA / "database" / "warrantywise.db"
UPLOADS = DATA / "uploads"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL,
 email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, expires TEXT NOT NULL,
 user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,
 user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 name TEXT NOT NULL, category TEXT NOT NULL, brand TEXT, model TEXT, serial TEXT,
 purchase_date TEXT NOT NULL, price REAL, duration INTEGER NOT NULL, unit TEXT NOT NULL,
 expiry_date TEXT NOT NULL, seller TEXT, notes TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY,
 product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
 filename TEXT NOT NULL, stored TEXT NOT NULL, mime TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS services(id INTEGER PRIMARY KEY,
 product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
 service_date TEXT NOT NULL, centre TEXT NOT NULL, description TEXT NOT NULL,
 cost REAL NOT NULL DEFAULT 0, status TEXT NOT NULL, notes TEXT);
"""

def connect():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    UPLOADS.mkdir(parents=True, exist_ok=True)
    con = connect(); con.executescript(SCHEMA); con.close()

def get_db():
    """One connection per request; commits if the request succeeds."""
    con = connect()
    try:
        yield con
        con.commit()
    finally:
        con.close()
