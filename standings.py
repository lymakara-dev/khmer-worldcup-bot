"""
FIFA World Cup group standings from TheSportsDB.

Note on the free key: the public test key ("3") only returns a handful of rows
(the leaders of the first groups). Set a personal SPORTSDB_KEY in .env to get the
full group tables — this module formats whatever the API returns.
"""
import html
from collections import defaultdict

import requests

import config
import flags

BASE = "https://www.thesportsdb.com/api/v1/json"
HEADERS = {"User-Agent": "fifa-worldcup-telegram-bot/1.0"}


def fetch_table() -> dict:
    """Return {group_name: [rows...]} sorted by group, then by rank."""
    url = (f"{BASE}/{config.SPORTSDB_KEY}/lookuptable.php"
           f"?l={config.FIFA_LEAGUE_ID}&s={config.SEASON}")
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    rows = (resp.json() or {}).get("table") or []

    groups = defaultdict(list)
    for r in rows:
        groups[r.get("strGroup") or "—"].append(r)
    for g in groups.values():
        g.sort(key=lambda r: int(r.get("intRank") or 99))
    return dict(sorted(groups.items()))


def _row_line(r: dict) -> str:
    rank = (r.get("intRank") or "").rjust(2)
    team = html.escape((r.get("strTeam") or "")[:13]).ljust(13)
    pl = (r.get("intPlayed") or "0").rjust(2)
    wdl = f"{r.get('intWin') or 0}-{r.get('intDraw') or 0}-{r.get('intLoss') or 0}".rjust(6)
    gd = (r.get("intGoalDifference") or "0")
    gd = (("+" + gd) if not gd.startswith("-") and gd != "0" else gd).rjust(3)
    pts = (r.get("intPoints") or "0").rjust(2)
    fl = flags.flag(r.get("strTeam") or "")
    fl = f" {fl}" if fl else ""
    return f"{rank} {team}{pl} {wdl} {gd} {pts}{fl}"


def format_blocks(max_chars: int = 3500) -> list:
    """Render the table into one or more <pre> message blocks for Telegram."""
    groups = fetch_table()
    if not groups:
        return []

    header = " #  Team          Pl  W-D-L  GD Pt"
    blocks, current = [], [header]
    size = len(header)
    for name, rows in groups.items():
        sep = f"── {name} ".ljust(33, "─")
        lines = [sep] + [_row_line(r) for r in rows]
        text = "\n".join(lines)
        if size + len(text) > max_chars and len(current) > 1:
            blocks.append(current)
            current, size = [header], len(header)
        current.append(text)
        size += len(text) + 1
    if len(current) > 1:
        blocks.append(current)

    # Wrap each block's lines in a single <pre> for monospaced alignment.
    return ["<pre>\n" + "\n".join(b) + "\n</pre>" for b in blocks]


if __name__ == "__main__":
    for b in format_blocks():
        print(b)
        print("---")
