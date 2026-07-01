"""
Find official FIFA match highlights from FIFA's **official YouTube channel**.

Strategy (keyless, no API):
  1. Search *within* FIFA's official channel (youtube.com/@FIFA/search) for the
     match. Because the search is scoped to FIFA's own channel, every result is
     official — and it covers the whole channel, not just the latest uploads, so
     we can find a highlight for every finished match (not only the newest one).
  2. Fall back to FIFA's channel RSS feed (latest uploads) if the search page
     can't be parsed.

The returned URL is a plain youtube.com/watch link, which Telegram renders as an
in-app playable preview (tap to watch without leaving the channel).
"""
import json
import re
import urllib.parse

import requests

# FIFA's official YouTube channel (youtube.com/@FIFA).
FIFA_HANDLE = "@FIFA"
FIFA_CHANNEL_ID = "UCpcTrCXblq78GZrTUTLWeBw"
FEED_URL = "https://www.youtube.com/feeds/videos.xml?channel_id=" + FIFA_CHANNEL_ID
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

_PREFER = ("highlight", "extended", "all the goals", "all goals")
_AVOID = ("press conference", "post-match", "reaction", "team feature", "preview",
          "pre-match", "interview", "the journey", "what it takes", "train before",
          "take questions", "matchday recap")

# Common naming differences between the data API and YouTube titles.
_ALIASES = {
    "USA": ["usa", "united states"],
    "United States": ["united states", "usa"],
    "South Korea": ["south korea", "korea republic"],
    "Korea Republic": ["korea republic", "south korea"],
    "Ivory Coast": ["ivory coast", "côte d'ivoire", "cote d'ivoire"],
    "Czech Republic": ["czech republic", "czechia"],
    "Bosnia-Herzegovina": ["bosnia", "herzegovina"],
}

# Positive results are cached for the process lifetime; misses are retried so a
# highlight that is published later still gets picked up.
_search_cache = {}
_feed_cache = None


def _aliases(team: str):
    return _ALIASES.get(team, [team.lower()])


def _mentions(title_lower: str, team: str) -> bool:
    return any(a in title_lower for a in _aliases(team))


def _fetch(url: str) -> str:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        return resp.text
    except Exception:
        return ""


def _parse_video_renderers(html: str):
    """Yield (videoId, title) from a YouTube page's embedded ytInitialData."""
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", html)
    if not m:
        return []
    try:
        data = json.loads(m.group(1))
    except json.JSONDecodeError:
        return []
    out = []

    def walk(o):
        if isinstance(o, dict):
            vr = o.get("videoRenderer")
            if vr and vr.get("videoId"):
                title = "".join(r.get("text", "")
                                for r in vr.get("title", {}).get("runs", []))
                out.append((vr["videoId"], title))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for i in o:
                walk(i)

    walk(data)
    return out


def _score(title: str, home: str, away: str, hs, as_) -> int:
    tl = title.lower()
    if not (_mentions(tl, home) and _mentions(tl, away)):
        return -1
    if any(bad in tl for bad in _AVOID):
        return -1
    score = 0
    if any(good in tl for good in _PREFER):
        score += 3
    if "2026" in title:
        score += 1
    if hs is not None and as_ is not None:
        if re.search(rf"{hs}\s*-\s*{as_}", title) or re.search(rf"{as_}\s*-\s*{hs}", title):
            score += 2
    return score


def _channel_search(query: str):
    url = f"https://www.youtube.com/{FIFA_HANDLE}/search?query=" + urllib.parse.quote(query)
    return _parse_video_renderers(_fetch(url))


def _fetch_feed():
    global _feed_cache
    if _feed_cache is not None:
        return _feed_cache
    xml = _fetch(FEED_URL)
    entries = []
    for e in re.findall(r"<entry>.*?</entry>", xml, re.S):
        t = re.search(r"<title>(.*?)</title>", e)
        v = re.search(r"<yt:videoId>(.*?)</yt:videoId>", e)
        if t and v:
            entries.append((v.group(1), t.group(1)))
    _feed_cache = entries
    return entries


def official_highlight(home: str, away: str, hs=None, as_=None) -> str:
    """Return the FIFA-official highlight URL for this match, or '' if none."""
    key = (home, away, str(hs), str(as_))
    if key in _search_cache:
        return _search_cache[key]

    candidates = _channel_search(f"{home} {away} highlights") or _fetch_feed()
    best = None
    for vid, title in candidates:
        s = _score(title, home, away, hs, as_)
        if s >= 0 and (best is None or s > best[0]):
            best = (s, vid)

    url = f"https://www.youtube.com/watch?v={best[1]}" if best else ""
    if url:  # cache hits only; retry misses on the next run
        _search_cache[key] = url
    return url


if __name__ == "__main__":
    for h, a, hs, as_ in [("Netherlands", "Morocco", 1, 1), ("USA", "Paraguay", 4, 1),
                          ("Mexico", "South Africa", 2, 0), ("Ivory Coast", "Norway", None, None)]:
        print(f"{h} vs {a} -> {official_highlight(h, a, hs, as_)}")
