from typing import Optional, List, Dict, Any
from pydantic import BaseModel, AnyHttpUrl

class MetadataRequest(BaseModel):
    url: AnyHttpUrl

class MetadataResponse(BaseModel):
    url: AnyHttpUrl
    final_url: Optional[str] = None
    status: int
    content_type: Optional[str] = None
    lang: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    canonical: Optional[str] = None
    keywords: Optional[List[str]] = None
    icons: List[str] = []
    images: List[str] = []
    og: Dict[str, Any] = {}
    twitter: Dict[str, Any] = {}
    feeds: List[str] = []
    author: Optional[str] = None
    site_name: Optional[str] = None
    cache_hit: bool = False
