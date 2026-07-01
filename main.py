"""
FIFA World Cup -> Telegram.

Posts a digest to your Telegram channel containing:
  * Today's match RESULTS (score, penalties, venue, round)
  * UPCOMING matches with their local date and kickoff time

Usage:
    python main.py            # build and post one digest
    python main.py --loop     # keep running, every RUN_INTERVAL_MINUTES
    python main.py --test     # send a single test message to Telegram
    python main.py --dry      # print the digest, do NOT post to Telegram
"""
import hashlib
import html
import json
import os
import sys
import time
import traceback
from datetime import datetime

import config
import fifa_matches
import flags
import highlights
import khmer
import standings
from telegram_sender import send_message, send_photo

try:
    from translator import translate
except Exception:  # translation is optional
    translate = None

DIVIDER = "━━━━━━━━━━━━━━━"


def _esc(text) -> str:
    return html.escape(str(text)) if text is not None else ""


def _team(name) -> str:
    """Country name prefixed with its flag emoji (name HTML-escaped)."""
    f = flags.flag(name)
    safe = _esc(name)
    return f"{f} {safe}" if f else safe


def _km_note(text: str) -> str:
    """Translate a short free-text note to Khmer; fall back to the original."""
    if config.INCLUDE_KHMER and translate and text:
        try:
            return translate(text)
        except Exception:
            pass
    return text


def _round_line(m: dict) -> str:
    if not m["round"]:
        return ""
    return f"🏆 {_esc(khmer.km_round(m['round']))}  ·  {_esc(m['round'])}"


def _result_caption(m: dict) -> str:
    lines = [
        f"⚽ <b>{_team(m['home'])}  {m['home_score']} - {m['away_score']}  {_team(m['away'])}</b>",
        "",
    ]
    if m["result_note"]:
        lines.append(f"🏅 {_esc(_km_note(m['result_note']))}")
    if m["round"]:
        lines.append(_round_line(m))
    if m["venue"]:
        lines.append(f"🏟️ {_esc(m['venue'])}")
    if m["spectators"]:
        try:
            crowd = khmer.km_num(format(int(m["spectators"]), ","))
            lines.append(f"👥 ទស្សនិកជន {crowd} នាក់")
        except (TypeError, ValueError):
            pass
    return "\n".join(lines)


def _upcoming_caption(m: dict) -> str:
    ko = m["kickoff_local"]
    lines = [f"⚽ <b>{_team(m['home'])}  ទល់នឹង  {_team(m['away'])}</b>", ""]
    if ko:
        lines.append(f"📅 {_esc(khmer.km_date(ko))}")
        lines.append(f"🕐 {_esc(khmer.km_time(ko))}  ({_esc(config.LOCAL_TZ_LABEL)})")
    else:
        lines.append("📅 មិនទាន់កំណត់ម៉ោង (Time TBD)")
    if m["round"]:
        lines.append(_round_line(m))
    if m["venue"]:
        lines.append(f"🏟️ {_esc(m['venue'])}")
    return "\n".join(lines)


def build_header(results: list, fixtures: list) -> str:
    today = datetime.now(fifa_matches._local_tz())
    return (
        "🏆 <b>ពានរង្វាន់ពិភពលោក FIFA ២០២៦</b>\n"
        "🏆 <b>FIFA WORLD CUP 2026</b>\n"
        f"📅 {_esc(khmer.km_date(today))}\n"
        f"{DIVIDER}\n"
        f"✅ ប្រកួតរួចរាល់ / Finished: <b>{khmer.km_num(len(results))}</b>\n"
        f"🔜 ប្រកួតបន្ត / Upcoming: <b>{khmer.km_num(len(fixtures))}</b>"
    )


def _brief_result(m: dict) -> str:
    extra = ""
    if m["result_note"] and "penal" in m["result_note"].lower():
        extra = " · ប៉េណាល់ទី (pen)"
    tail = f" · {_esc(m['round'])}" if m["round"] else ""
    return f"✅ {_team(m['home'])} <b>{m['home_score']}-{m['away_score']}</b> {_team(m['away'])}{tail}{extra}"


def _brief_upcoming(m: dict) -> str:
    ko = m["kickoff_local"]
    when = f"{khmer.km_date_short(ko)} · {khmer.km_time(ko)}" if ko else "TBD"
    return f"🔜 {_team(m['home'])} ទល់នឹង {_team(m['away'])} · {_esc(when)}"


def build_brief(results: list, fixtures: list) -> str:
    """One overview message: a one-line summary of every match."""
    parts = ["📋 <b>សង្ខេប / SUMMARY</b>"]
    parts.append(f"\n<b>✅ លទ្ធផល / Finished ({khmer.km_num(len(results))})</b>")
    parts += [_brief_result(m) for m in results] if results else ["—"]
    parts.append(f"\n<b>🔜 ប្រកួតបន្ត / Upcoming ({khmer.km_num(len(fixtures))})</b>")
    parts += [_brief_upcoming(m) for m in fixtures] if fixtures else ["—"]
    return "\n".join(parts)


def build_cards(results: list, fixtures: list) -> list:
    """A flat, ordered list of cards to send.

    Each card is a dict: {"image": url|None, "caption": str, "video": url|None}.
    When "video" is set, the card is sent as text with the YouTube link so
    Telegram renders an in-app playable preview (watchable inside the channel).

    Order: brief summary → standings → detailed results (with video) → detailed upcoming.
    """
    cards = [{"caption": build_brief(results, fixtures)}]

    try:
        blocks = standings.format_blocks()
    except Exception:
        blocks = []
    if blocks:
        cards.append({"caption": "📊 <b>ចំណាត់ថ្នាក់ក្រុម</b>\n📊 <b>GROUP STANDINGS</b>"})
        for b in blocks:
            cards.append({"caption": b})

    if results:
        cards.append({"caption": "✅ <b>លទ្ធផលលម្អិត</b>\n✅ <b>RESULTS IN DETAIL</b>"})
        for m in results:
            caption = _result_caption(m)
            video = highlights.official_highlight(
                m["home"], m["away"], m["home_score"], m["away_score"])
            if video:
                caption += ("\n\n🎬 <b>វីដេអូហៃឡាយផ្លូវការ FIFA</b> / Official FIFA highlights:\n"
                            f"{video}")
            cards.append({"image": None if video else m["image"],
                          "caption": caption, "video": video})

    if fixtures:
        cards.append({"caption": "🔜 <b>ការប្រកួតបន្តលម្អិត</b>\n🔜 <b>UPCOMING IN DETAIL</b>"})
        for m in fixtures:
            cards.append({"image": m["image"], "caption": _upcoming_caption(m)})
    return cards


def _digest_fingerprint(results: list, fixtures: list) -> str:
    """Stable hash of the data so --loop doesn't repost an unchanged digest."""
    key = json.dumps(
        {
            "results": [(m["id"], m["home_score"], m["away_score"]) for m in results],
            "fixtures": [(m["id"]) for m in fixtures],
        },
        sort_keys=True,
    )
    return hashlib.sha256(key.encode()).hexdigest()


def _load_last_fingerprint() -> str:
    if os.path.exists(config.SEEN_FILE):
        try:
            with open(config.SEEN_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data.get("fingerprint", "")
        except Exception:
            return ""
    return ""


def _save_fingerprint(fp: str):
    with open(config.SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump({"fingerprint": fp, "updated": datetime.now().isoformat()}, f, indent=2)


def _send_card(card: dict) -> bool:
    caption = card["caption"]
    # A video card keeps the URL in the message text so Telegram shows an
    # in-app playable preview; photo captions don't render link previews.
    if card.get("video"):
        return send_message(caption)
    if card.get("image"):
        return send_photo(card["image"], caption)
    return send_message(caption)


def run_once(dry: bool = False, force: bool = False):
    print("Fetching FIFA World Cup data...")
    results = fifa_matches.finished_matches()
    fixtures = fifa_matches.upcoming_matches()
    print(f"  {len(results)} finished, {len(fixtures)} upcoming")

    header = build_header(results, fixtures)
    cards = build_cards(results, fixtures)

    if dry:
        print("\n----- HEADER -----\n")
        print(header)
        for c in cards:
            tag = "video" if c.get("video") else ("poster: " + (c.get("image") or "none"))
            print(f"\n----- CARD ({tag}) -----\n{c['caption']}")
        return

    fp = _digest_fingerprint(results, fixtures)
    if not force and fp == _load_last_fingerprint():
        print("  No change since last post — skipping.")
        return

    sent = 1 if send_message(header) else 0
    for card in cards:
        if _send_card(card):
            sent += 1
        time.sleep(1)  # be gentle with the Telegram API

    if sent:
        _save_fingerprint(fp)
        print(f"  Posted {sent} message(s) to Telegram ✅")
    else:
        print("  Telegram send failed ❌")


def main():
    args = sys.argv[1:]
    if "--test" in args:
        send_message("✅ Test message from your FIFA World Cup bot.")
        return
    dry = "--dry" in args
    force = "--force" in args
    if "--loop" in args:
        print(f"Loop mode: every {config.RUN_INTERVAL_MINUTES} min. Ctrl+C to stop.")
        while True:
            try:
                run_once(dry=dry, force=force)
            except Exception:
                traceback.print_exc()
            time.sleep(config.RUN_INTERVAL_MINUTES * 60)
    else:
        run_once(dry=dry, force=force)


if __name__ == "__main__":
    main()
