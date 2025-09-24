import os, tldextract, requests
from typing import List, Optional

def _is_social(url: str) -> bool:
    social = ["facebook.com", "instagram.com", "linkedin.com",
              "twitter.com", "x.com", "youtube.com"]
    return any(s in url for s in social)

def _registrable(domain_or_url: str) -> str:
    if "://" in domain_or_url:
        host = domain_or_url.split("/", 3)[2]
    else:
        host = domain_or_url
    ext = tldextract.extract(host)
    return f"{ext.domain}.{ext.suffix}" if ext.suffix else ext.domain

def choose_domain(candidates: List[str]) -> Optional[str]:
    clean = [c for c in candidates if not _is_social(c)]
    if not clean:
        clean = candidates
    clean_domains = [_registrable(c) for c in clean]
    for d in clean_domains:
        if d.endswith(".com"):
            return d
    return clean_domains[0] if clean_domains else None

def serpapi(company: str, serpapi_key: str, max_results: int = 1) -> List[str]:
    """
    Query SerpAPI and return a list of links (top results).
    max_results=1 to conserve credits (change if you need more).
    """
    url = "https://serpapi.com/search.json"
    params = {"engine": "google", "q": f"{company} official site", "api_key": serpapi_key}
    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()
    data = r.json()
    links = []
    for item in data.get("organic_results", [])[:max_results]:
        link = item.get("link", "")
        if link:
            links.append(link)
    return links

def find_domain(company: str) -> Optional[str]:
    serp_key = os.getenv("SERPAPI_KEY", "").strip()
    if not serp_key:
        print("⚠️ SERPAPI_KEY not found in environment")
        return None

    print(f"🔎 Querying SerpAPI for {company} ...")
    try:
        candidates = serpapi(company, serp_key, max_results=1)
        print(f" → got {len(candidates)} candidate(s): {candidates}")
        chosen = choose_domain(candidates)
        print(f" → chosen domain: {chosen}")
        return chosen
    except Exception as e:
        print(f"SerpAPI error for {company}: {e}")
        return None
