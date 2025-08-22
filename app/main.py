import os
from fastapi import FastAPI, HTTPException, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pydantic import AnyHttpUrl
from app.models import MetadataResponse
from app.cache import get_cache, set_cache
from app.scraper import fetch_html, parse_metadata
from app.auth import check_key, increment_usage, get_usage_today, get_quota_for_tier

load_dotenv()

CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "86400"))
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",")]
MAX_HTML_BYTES = int(os.getenv("MAX_HTML_BYTES", "3000000"))
REQUEST_TIMEOUT_SECONDS = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "10"))
USER_AGENT = os.getenv("USER_AGENT", "MetaBot/1.0 (+https://example.com/bot) Python-Httpx")
AUTH_REQUIRED = os.getenv("AUTH_REQUIRED", "1")

app = FastAPI(title="Metadata Scraper API", version="1.1.0", description="Fetch title, description, icons, OpenGraph/Twitter metadata, and feeds. Monetization-ready with API keys and quotas.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS if ALLOWED_ORIGINS != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/v1/metadata", response_model=MetadataResponse, summary="Get webpage metadata")
async def get_metadata(url: AnyHttpUrl = Query(..., description="Public URL to fetch"),
                       x_api_key: str = Header(None, alias='X-API-Key')):
    url_str = str(url)
    # Auth + quotas
    tier = check_key(x_api_key)
    if AUTH_REQUIRED not in ("0", "false", "False"):
        used = get_usage_today(x_api_key)
        quota = get_quota_for_tier(tier)
        if used >= quota:
            raise HTTPException(status_code=429, detail=f"Daily quota exceeded for your plan ({used}/{quota}). Upgrade or wait until reset.")

    # Cache
    cached = get_cache(url_str, CACHE_TTL_SECONDS)
    if cached:
        return MetadataResponse(**cached, cache_hit=True)

    # Fetch
    try:
        status, html, content_type, final_url = await fetch_html(url_str, REQUEST_TIMEOUT_SECONDS, USER_AGENT, MAX_HTML_BYTES)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error fetching URL: {e}")

    if status >= 400:
        raise HTTPException(status_code=status, detail=f"Upstream returned status {status}")

    md = parse_metadata(html, final_url)
    payload = dict(
        url=url_str,
        final_url=final_url,
        status=status,
        content_type=content_type,
        lang=md.get("lang"),
        title=md.get("title"),
        description=md.get("description"),
        canonical=md.get("canonical"),
        keywords=md.get("keywords"),
        icons=md.get("icons", []),
        images=md.get("images", []),
        og=md.get("og", {}),
        twitter=md.get("twitter", {}),
        feeds=md.get("feeds", []),
        author=md.get("author"),
        site_name=md.get("site_name"),
        cache_hit=False,
    )

    set_cache(url_str, payload)
    if AUTH_REQUIRED not in ("0", "false", "False"):
        increment_usage(x_api_key)
    return MetadataResponse(**payload)

@app.get("/v1/me/usage", summary="Get today's usage and quota for your API key")
async def me_usage(x_api_key: str = Header(None, alias='X-API-Key')):
    tier = check_key(x_api_key)
    used = get_usage_today(x_api_key)
    quota = get_quota_for_tier(tier)
    return {"tier": tier, "used_today": used, "quota": quota}
