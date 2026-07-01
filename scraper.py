"""
Scrapes news/headlines from FIFA.com.

FIFA.com is a Next.js site, so the most reliable data lives in a <script id="__NEXT_DATA__">
JSON blob rather than in the visible HTML. We try that first, then fall back to parsing
links in the raw HTML. If FIFA changes their site, the FALLBACK selectors in
`_extract_from_html` are the most likely thing you'll need to tweak.
"""
import json
import re
import requests
from bs4 import BeautifulSoup

HEADERS = {
    # A normal browser User-Agent. Some sites block the default python one.
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def fetch_page(url: str) -> str:
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.text


def _walk(obj):
    """Recursively yield every dict found inside a nested JSON structure."""
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk(v)
    elif isinstance(obj, list):
        for item in obj:
            yield from _walk(item)


def _extract_from_next_data(html: str, base_url: str):
    """Pull article-like objects out of the embedded Next.js JSON."""
    soup = BeautifulSoup(html, "html.parser")
    tag = soup.find("script", id="__NEXT_DATA__")
    if not tag or not tag.string:
        return []

    try:
        data = json.loads(tag.string)
    except json.JSONDecodeError:
        return []

    articles = []
    seen_titles = set()
    for node in _walk(data):
        # Heuristic: an article usually has a title plus a link/slug.
        title = node.get("title") or node.get("headline") or node.get("name")
        url = node.get("url") or node.get("slug") or node.get("link") or node.get("href")
        if not title or not url or not isinstance(title, str):
            continue
        title = title.strip()
        if len(title) < 15 or title in seen_titles:
            continue
        if isinstance(url, str) and url.startswith("/"):
            url = base_url.rstrip("/") + url
        summary = node.get("description") or node.get("summary") or node.get("teaser") or ""
        seen_titles.add(title)
        articles.append({"title": title, "url": str(url), "summary": str(summary).strip()})
    return articles


def _extract_from_html(html: str, base_url: str):
    """Fallback: grab anchor tags that look like news articles."""
    soup = BeautifulSoup(html, "html.parser")
    articles = []
    seen = set()
    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        href = a["href"]
        # Keep links that point at articles/news and have a real headline.
        if len(text) < 20:
            continue
        if not re.search(r"(article|news|/en/)", href):
            continue
        if href.startswith("/"):
            href = base_url.split("/en")[0].rstrip("/") + href
        if href in seen:
            continue
        seen.add(href)
        articles.append({"title": text, "url": href, "summary": ""})
    return articles


def scrape_fifa(url: str):
    """Return a list of {title, url, summary} dicts, newest-ish first."""
    html = fetch_page(url)
    base = "https://www.fifa.com"
    articles = _extract_from_next_data(html, base)
    if not articles:
        articles = _extract_from_html(html, base)
    return articles


if __name__ == "__main__":
    import config
    items = scrape_fifa(config.FIFA_URL)
    print(f"Found {len(items)} items\n")
    for it in items[:10]:
        print("-", it["title"])
        print("  ", it["url"])
