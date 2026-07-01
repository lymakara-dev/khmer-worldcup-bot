"""
Fetch FIFA World Cup match data (results + upcoming fixtures) from TheSportsDB.

Why this instead of scraping fifa.com:
- fifa.com is a JavaScript-rendered app; a plain HTTP request returns an empty
  shell (no headlines, no fixtures), so the old scraper found 0 items.
- TheSportsDB exposes structured match data (teams, scores, venue, kickoff time)
  via a free, keyless API. The FIFA World Cup league id is 4429.

Endpoints used (free test key "3"):
  eventspastleague.php?id=4429   -> recently finished matches (with scores)
  eventsnextleague.php?id=4429   -> upcoming fixtures (with kickoff timestamps)
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import requests

import config

BASE = "https://www.thesportsdb.com/api/v1/json"
HEADERS = {"User-Agent": "fifa-worldcup-telegram-bot/1.0"}

# TheSportsDB returns intRound as a number; for the World Cup the knockout
# rounds map to these names. Group-stage matchdays come through as 1/2/3.
_KNOCKOUT_ROUNDS = {
    "32": "Round of 32",
    "16": "Round of 16",
    "8": "Quarter-final",
    "4": "Semi-final",
    "3": "Third-place play-off",
    "2": "Final",
    "1": "Final",
}


def _get(path: str) -> dict:
    url = f"{BASE}/{config.SPORTSDB_KEY}/{path}"
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.json() or {}


def _local_tz() -> ZoneInfo:
    return ZoneInfo(config.LOCAL_TZ)


def _kickoff_utc(ev: dict):
    """Return a timezone-aware UTC datetime for the event, or None."""
    ts = ev.get("strTimestamp")
    if ts:
        try:
            dt = datetime.fromisoformat(ts.replace("Z", ""))
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    # Fallback: combine dateEvent + strTime (both UTC).
    date, time = ev.get("dateEvent"), ev.get("strTime")
    if date and time:
        try:
            dt = datetime.fromisoformat(f"{date}T{time[:8]}")
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return None


def round_name(ev: dict) -> str:
    r = str(ev.get("intRound") or "").strip()
    if not r:
        return ""
    # Only treat the big numbers as knockout names; small ones are group rounds.
    if r in {"32", "16", "8"}:
        return _KNOCKOUT_ROUNDS[r]
    if r in {"1", "2", "3"}:
        # Ambiguous (group matchday vs final). The strStage/strSeason rarely
        # disambiguate on the free tier, so present it plainly.
        return f"Group Stage · Matchday {r}"
    return f"Round {r}"


def _has_score(ev: dict) -> bool:
    return ev.get("intHomeScore") is not None and ev.get("intAwayScore") is not None


def _best_image(ev: dict) -> str:
    """Pick the nicest available artwork for the match (poster first)."""
    for key in ("strPoster", "strThumb", "strBanner", "strFanart", "strLeagueBadge"):
        url = ev.get(key)
        if url:
            return url
    return ""


def normalize(ev: dict) -> dict:
    """Turn a raw API event into the fields we display."""
    utc = _kickoff_utc(ev)
    local = utc.astimezone(_local_tz()) if utc else None
    venue_bits = [ev.get("strVenue"), ev.get("strCity"), ev.get("strCountry")]
    venue = ", ".join(b for b in venue_bits if b)
    return {
        "image": _best_image(ev),
        "id": ev.get("idEvent"),
        "home": ev.get("strHomeTeam") or "?",
        "away": ev.get("strAwayTeam") or "?",
        "home_score": ev.get("intHomeScore"),
        "away_score": ev.get("intAwayScore"),
        "result_note": (ev.get("strResult") or "").strip(),
        "round": round_name(ev),
        "venue": venue,
        "spectators": ev.get("intSpectators"),
        "status": ev.get("strStatus") or "",
        "kickoff_utc": utc,
        "kickoff_local": local,
        "local_date": local.date() if local else None,
        "has_score": _has_score(ev),
    }


def fetch_past() -> list:
    events = _get(f"eventspastleague.php?id={config.FIFA_LEAGUE_ID}").get("events") or []
    return [normalize(e) for e in events]


def fetch_next() -> list:
    events = _get(f"eventsnextleague.php?id={config.FIFA_LEAGUE_ID}").get("events") or []
    return [normalize(e) for e in events]


def fetch_season() -> list:
    path = f"eventsseason.php?id={config.FIFA_LEAGUE_ID}&s={config.SEASON}"
    try:
        events = _get(path).get("events") or []
    except Exception:
        events = []
    return [normalize(e) for e in events]


def _dedupe(matches: list) -> list:
    seen, out = set(), []
    for m in matches:
        if m["id"] and m["id"] not in seen:
            seen.add(m["id"])
            out.append(m)
    return out


_FAR_PAST = datetime.min.replace(tzinfo=timezone.utc)


def finished_matches() -> list:
    """Every finished match we can see, most recent first.

    Combines the past-league feed with the full-season feed so we get as many
    completed matches as the API key allows (a paid key returns the whole event)."""
    done = [m for m in _dedupe(fetch_past() + fetch_season()) if m["has_score"]]
    done.sort(key=lambda m: m["kickoff_utc"] or _FAR_PAST, reverse=True)
    return done


def upcoming_matches(limit: int = None) -> list:
    """Every not-yet-played fixture we can see, soonest first."""
    limit = limit or config.MAX_UPCOMING
    fixtures = [m for m in _dedupe(fetch_next() + fetch_season())
                if not m["has_score"] and m["kickoff_utc"]]
    fixtures.sort(key=lambda m: m["kickoff_utc"])
    return fixtures[:limit]


if __name__ == "__main__":
    print("FIFA World Cup — finished matches:")
    for m in finished_matches():
        print(f"  {m['home']} {m['home_score']}-{m['away_score']} {m['away']}"
              f"  ({m['result_note'] or m['round']})")
    print("\nUpcoming:")
    for m in upcoming_matches():
        ko = m["kickoff_local"].strftime("%a %d %b %Y · %H:%M") if m["kickoff_local"] else "TBD"
        print(f"  {m['home']} vs {m['away']}  —  {ko}")
