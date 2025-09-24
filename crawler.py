import os, re, time
from typing import Set, List, Optional
import requests
from bs4 import BeautifulSoup

EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)

def fetch(url: str, timeout: int = 15, ua: Optional[str] = None) -> Optional[requests.Response]:
    headers = {"User-Agent": ua or os.getenv("USER_AGENT", "Mozilla/5.0")}
    try:
        r = requests.get(url, timeout=timeout, headers=headers, allow_redirects=True)
        r.raise_for_status()
        return r
    except Exception:
        return None

def emails_on_url(url: str) -> Set[str]:
    r = fetch(url)
    if not r:
        return set()
    ctype = r.headers.get("Content-Type", "")
    if "application/pdf" in ctype:
        # crude text scan; for better results use pdfminer.six
        try:
            text = r.content.decode("latin1", errors="ignore")
            return set(EMAIL_RE.findall(text))
        except Exception:
            return set()
    else:
        soup = BeautifulSoup(r.text, "lxml")
        txt = soup.get_text(" ")
        found = set(EMAIL_RE.findall(txt))
        # also look for mailto links
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("mailto:"):
                found.add(href.split("mailto:",1)[1])
        return found

def build_target_urls(domain: str, paths: List[str]) -> List[str]:
    base = f"https://{domain}"
    return [base + p for p in paths]
