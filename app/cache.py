import sqlite3, json, time, os
from typing import Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "cache.sqlite3")

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("CREATE TABLE IF NOT EXISTS cache (url TEXT PRIMARY KEY, created_at INTEGER, data TEXT)")
    return conn

def set_cache(url: str, data: dict) -> None:
    conn = get_conn()
    with conn:
        conn.execute("REPLACE INTO cache (url, created_at, data) VALUES (?, ?, ?)", (url, int(time.time()), json.dumps(data)))
    conn.close()

def get_cache(url: str, ttl_seconds: int) -> Optional[dict]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT created_at, data FROM cache WHERE url = ?", (url,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    created_at, data = row
    if int(time.time()) - int(created_at) <= ttl_seconds:
        try:
            return json.loads(data)
        except Exception:
            return None
    return None
