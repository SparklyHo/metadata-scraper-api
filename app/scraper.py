from typing import Dict, Any, List, Optional
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import httpx

def absolutize(url: str, base: str) -> str:
    try:
        return urljoin(base, url)
    except Exception:
        return url

def extract_text(meta_value: Optional[str]) -> Optional[str]:
    if not meta_value:
        return None
    value = meta_value.strip()
    return value or None

async def fetch_html(url: str, timeout: int, user_agent: str, max_bytes: int):
    headers = {"User-Agent": user_agent, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"}
    async with httpx.AsyncClient(follow_redirects=True, timeout=timeout, headers=headers) as client:
        resp = await client.get(url)
        ct = resp.headers.get("content-type", "")
        content = resp.content[:max_bytes]
        text = resp.text if len(resp.content) <= max_bytes else content.decode(resp.encoding or "utf-8", errors="ignore")
        return resp.status_code, text, ct, str(resp.url)

def parse_metadata(html: str, base_url: str) -> Dict[str, Any]:
    soup = BeautifulSoup(html, "lxml")
    out: Dict[str, Any] = {}

    html_tag = soup.find("html")
    if html_tag and html_tag.get("lang"):
        out["lang"] = html_tag.get("lang")

    title = soup.title.string.strip() if soup.title and soup.title.string else None
    out["title"] = title

    def meta_value(*names):
        for name in names:
            tag = soup.find("meta", attrs={"name": name}) or soup.find("meta", attrs={"property": name})
            if tag and tag.get("content"):
                return extract_text(tag.get("content"))
        return None

    out["description"] = meta_value("description", "og:description")
    kws = meta_value("keywords")
    out["keywords"] = [k.strip() for k in kws.split(",")] if kws else None
    out["author"] = meta_value("author")

    link_canon = soup.find("link", rel=lambda v: v and "canonical" in v.lower())
    if link_canon and link_canon.get("href"):
        out["canonical"] = absolutize(link_canon.get("href"), base_url)

    icons: List[str] = []
    for rel in ["icon", "shortcut icon", "apple-touch-icon", "apple-touch-icon-precomposed", "mask-icon"]:
        for link in soup.find_all("link", rel=lambda v, rel=rel: v and rel in v.lower()):
            href = link.get("href")
            if href:
                icons.append(absolutize(href, base_url))
    out["icons"] = list(dict.fromkeys(icons))

    og: Dict[str, Any] = {}
    for tag in soup.find_all("meta", attrs={"property": True, "content": True}):
        prop = tag.get("property", "")
        if prop.lower().startswith("og:"):
            og[prop[3:]] = extract_text(tag["content"])
    out["og"] = og

    tw: Dict[str, Any] = {}
    for tag in soup.find_all("meta", attrs={"name": True, "content": True}):
        name = tag.get("name", "")
        if name.lower().startswith("twitter:"):
            tw[name[8:]] = extract_text(tag["content"])
    out["twitter"] = tw

    out["site_name"] = og.get("site_name")

    images: List[str] = []
    if og.get("image"):
        images.append(absolutize(og["image"], base_url))
    if tw.get("image"):
        images.append(absolutize(tw["image"], base_url))
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src")
        if src:
            images.append(absolutize(src, base_url))
        if len(images) >= 10:
            break
    out["images"] = list(dict.fromkeys(images))

    feeds: List[str] = []
    for link in soup.find_all("link", rel=True, type=True, href=True):
        rel = (",".join(link.get("rel")) if isinstance(link.get("rel"), list) else str(link.get("rel"))).lower()
        typ = link.get("type", "").lower()
        if ("alternate" in rel) and (typ in ("application/rss+xml", "application/atom+xml", "application/json")):
            feeds.append(absolutize(link["href"], base_url))
    out["feeds"] = list(dict.fromkeys(feeds))

    return out
