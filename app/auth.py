from dotenv import load_dotenv
load_dotenv()
import sqlite3, os, datetime, secrets
from fastapi import HTTPException

DB_DIR = os.getenv("DB_DIR", os.path.join(os.path.dirname(__file__), ".."))
DB_PATH = os.path.join(DB_DIR, "keys.sqlite3")

QUOTAS = {
    "free": int(os.getenv("QUOTA_FREE", "100")),
    "starter": int(os.getenv("QUOTA_STARTER", "5000")),
    "pro": int(os.getenv("QUOTA_PRO", "50000")),
    "enterprise": 10**9,
}

def _ensure_dirs():
    os.makedirs(DB_DIR, exist_ok=True)

def get_conn():
    _ensure_dirs()
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("CREATE TABLE IF NOT EXISTS api_keys (key TEXT PRIMARY KEY, tier TEXT, active INTEGER DEFAULT 1)")
    conn.execute("CREATE TABLE IF NOT EXISTS usage (key TEXT, date TEXT, count INTEGER, PRIMARY KEY (key, date))")
    return conn

def create_key(key: str = None, tier: str = "free") -> str:
    if not key:
        key = secrets.token_hex(16)
    conn = get_conn()
    with conn:
        conn.execute("INSERT OR REPLACE INTO api_keys (key, tier, active) VALUES (?, ?, 1)", (key, tier))
    conn.close()
    return key

def deactivate_key(key: str):
    conn = get_conn()
    with conn:
        conn.execute("UPDATE api_keys SET active = 0 WHERE key = ?", (key,))
    conn.close()

def check_key(api_key: str) -> str:
    if os.getenv("AUTH_REQUIRED", "1") in ("0", "false", "False"):
        return "free"
    if not api_key:
        raise HTTPException(status_code=401, detail="Missing API key (use 'X-API-Key' header)")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT tier, active FROM api_keys WHERE key = ?", (api_key,))
    row = cur.fetchone()
    conn.close()
    if not row or not row[1]:
        raise HTTPException(status_code=403, detail="Invalid or inactive API key")
    return row[0]

def _today_iso() -> str:
    return datetime.date.today().isoformat()

def increment_usage(api_key: str):
    today = _today_iso()
    conn = get_conn()
    with conn:
        conn.execute(
            "INSERT INTO usage (key, date, count) VALUES (?, ?, 1) "
            "ON CONFLICT(key, date) DO UPDATE SET count = count + 1",
            (api_key, today),
        )
    conn.close()

def get_usage_today(api_key: str) -> int:
    today = _today_iso()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT count FROM usage WHERE key = ? AND date = ?", (api_key, today))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else 0

def get_quota_for_tier(tier: str) -> int:
    return QUOTAS.get(tier, QUOTAS["free"])
