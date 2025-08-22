# Metadata Scraper API (Monetization-Ready)

Fetch page metadata (title, description, icons, OpenGraph/Twitter tags, feeds) for any public URL.
Includes API-key auth, daily quotas, and usage tracking in SQLite.

## Quick Start (Windows PowerShell)

```powershell
# 1) Create & activate venv
python -m venv .venv
.\.venv\Scriptsctivate.bat

# 2) Install deps
pip install -r requirements.txt

# 3) Configure env
cp .env.example .env

# 4) Create an API key (tier: free|starter|pro)
$env:TIER="free"; python scripts/create_key.py

# 5) Run
python -m uvicorn app.main:app --reload --port 8000
# Open http://127.0.0.1:8000/docs
```

### Use it
```
GET http://127.0.0.1:8000/v1/metadata?url=https://example.com
X-API-Key: <your-key>
```
Check usage:
```
GET http://127.0.0.1:8000/v1/me/usage
X-API-Key: <your-key>
```

## Docker
```bash
docker build -t metadata-scraper:monetized .
docker run -p 8080:8080   -e AUTH_REQUIRED=1   -e QUOTA_FREE=100 -e QUOTA_STARTER=5000 -e QUOTA_PRO=50000   -e DB_DIR=/data   -v $PWD/vol-data:/data   metadata-scraper:monetized
# http://127.0.0.1:8080/docs
```

## Config
- `CACHE_TTL_SECONDS` – cache TTL seconds (default 86400 = 1 day)
- `ALLOWED_ORIGINS` – CORS allowlist (default `*`)
- `MAX_HTML_BYTES` – max bytes to parse (default 3 MB)
- `REQUEST_TIMEOUT_SECONDS` – HTTP timeout (default 10s)
- `USER_AGENT` – identify your bot

Monetization:
- `AUTH_REQUIRED` – require API key (1=yes, 0=off for dev)
- `QUOTA_FREE`, `QUOTA_STARTER`, `QUOTA_PRO` – daily limits
- `DB_DIR` – where to store keys/usage DB (mount a volume in prod)
