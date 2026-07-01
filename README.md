<div align="center">

# ⚽ FIFA World Cup → Telegram Bot

**Automatically posts a bilingual (🇰🇭 Khmer + 🇬🇧 English) FIFA World Cup 2026 digest to your Telegram channel — results, standings, official highlights, and upcoming fixtures.**

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-Bot%20API-26A5E4?logo=telegram&logoColor=white)
![Data](https://img.shields.io/badge/Data-TheSportsDB-00A651)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

</div>

---

## ✨ What it does

Every run, the bot fetches the latest FIFA World Cup data and posts a clean, card-based digest to your channel:

| Section | Details |
| --- | --- |
| ✅ **Results** | Score, penalties, round, venue, attendance — plus the 🎬 **official FIFA highlight video**, sourced from FIFA's official YouTube channel and posted so it plays *inside* Telegram. |
| 📊 **Group standings** | A monospaced table per group — rank, played, W-D-L, goal difference, and points. |
| 🔜 **Upcoming matches** | Each fixture with its **local date and kickoff time** in your timezone. |
| 🇫🇷 **Flags everywhere** | Every country is shown next to its flag emoji. |
| 🇰🇭 **Khmer localization** | Labels, dates, numerals, and round names are hand-written in Khmer; free-text notes (e.g. "win on penalties") are optionally machine-translated. |

The bot is **idempotent**: it stores a fingerprint of the last digest (`seen.json`) and only reposts when results or fixtures actually change — so it never spams your channel.

---

## 🚀 Quick start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure (fill in your Telegram bot token + channel)
cp .env.example .env
nano .env

# 3. Preview the digest without posting
python main.py --dry

# 4. Post it for real
python main.py
```

> **New here?** Follow the complete, step-by-step **[Setup Guide → SETUP.md](SETUP.md)** — it covers creating the bot, getting a channel ID, running on a schedule, and troubleshooting.

---

## 🧩 How it works

```
                 ┌──────────────────────┐
                 │      main.py         │  builds header + cards, dedupes,
                 │  (orchestrator/CLI)  │  fingerprints, posts, loops
                 └──────────┬───────────┘
        ┌───────────────────┼────────────────────┐
        ▼                   ▼                     ▼
┌───────────────┐  ┌──────────────┐   ┌────────────────────┐
│ fifa_matches  │  │  standings   │   │    highlights      │
│ results +     │  │ group tables │   │ official FIFA      │
│ fixtures      │  │              │   │ YouTube highlights │
│ (TheSportsDB) │  │ (TheSportsDB)│   │ (keyless scrape)   │
└───────────────┘  └──────────────┘   └────────────────────┘
        │                   │                     │
        └───────────────────┴─────────┬───────────┘
                                       ▼
                       ┌────────────────────────────┐
                       │  khmer · flags · translator │  localization layer
                       └──────────────┬─────────────┘
                                      ▼
                        ┌──────────────────────────┐
                        │     telegram_sender      │  Telegram Bot API
                        └──────────────────────────┘
```

**Why TheSportsDB instead of scraping fifa.com?** fifa.com is a JavaScript-rendered app — a plain HTTP request returns an empty shell with no data. [TheSportsDB](https://www.thesportsdb.com) exposes structured fixtures, results, and standings through a free API (World Cup league id `4429`).

---

## 📁 Project structure

| File | Purpose |
| --- | --- |
| `main.py` | Orchestrator + CLI. Builds the digest, dedupes, fingerprints, and posts. |
| `config.py` | Central configuration — reads everything from `.env`. |
| `fifa_matches.py` | Fetches and normalizes results + upcoming fixtures from TheSportsDB. |
| `standings.py` | Fetches group tables and renders them as monospaced Telegram blocks. |
| `highlights.py` | Finds the official FIFA highlight for a match (keyless YouTube search). |
| `telegram_sender.py` | Thin wrapper over the Telegram Bot API (`sendMessage` / `sendPhoto`). |
| `khmer.py` | Hand-written Khmer numerals, dates, and round names. |
| `flags.py` | Maps national-team names to flag emojis. |
| `translator.py` | Optional Google translation of free-text notes to Khmer. |
| `.env.example` | Template for your configuration. |
| `seen.json` | Auto-generated fingerprint of the last digest (safe to delete). |
| `scraper.py`, `summarizer.py` | ⚠️ Legacy from the old news-scraping version — **not used** by `main.py`. |

---

## ⚙️ Configuration (`.env`)

| Variable | Default | Description |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | — | **Required.** From [@BotFather](https://t.me/BotFather). |
| `TELEGRAM_CHANNEL_ID` | — | **Required.** `@yourchannel` (public) or a numeric id like `-1001234567890`. |
| `SPORTSDB_KEY` | `3` | Free public test key. Get a personal key for full standings & more results. |
| `FIFA_LEAGUE_ID` | `4429` | TheSportsDB league id for the FIFA World Cup. |
| `SEASON` | `2026` | Season used for the standings table. |
| `LOCAL_TZ` | `Asia/Phnom_Penh` | IANA timezone for kickoff times and the "today" window. |
| `LOCAL_TZ_LABEL` | `ម៉ោងនៅកម្ពុជា` | Friendly label shown next to kickoff times. |
| `MAX_UPCOMING` | `8` | How many upcoming fixtures to list per digest. |
| `INCLUDE_KHMER` | `true` | Translate free-text notes to Khmer (Khmer labels/dates always show). |
| `TARGET_LANG` | `km` | Target language for translation. |
| `RUN_INTERVAL_MINUTES` | `60` | Minutes between runs in `--loop` mode. |
| `SEEN_FILE` | `seen.json` | Where the last-digest fingerprint is stored. |

> 🔑 **Standings on the free key:** the public test key `3` only returns a few standings rows (group leaders). Set a personal free `SPORTSDB_KEY` from [thesportsdb.com](https://www.thesportsdb.com) to get the complete group tables — the formatter adapts automatically.

---

## 🖥️ Usage

```bash
python main.py            # build and post one digest
python main.py --loop     # keep running, posting every RUN_INTERVAL_MINUTES
python main.py --dry      # print the digest to the terminal, do NOT post
python main.py --force    # post even if the data hasn't changed
python main.py --test     # send a single test message to your channel
```

Each module can also be run on its own for debugging:

```bash
python telegram_sender.py   # post a test message
python fifa_matches.py      # print results + upcoming fixtures
python standings.py         # print the group standings table
python highlights.py        # test the highlight matcher
python flags.py             # sanity-check flag lookups
```

---

## 📦 Requirements

- **Python 3.9+** (uses the standard-library `zoneinfo`)
- Dependencies in [`requirements.txt`](requirements.txt): `requests`, `beautifulsoup4`, `deep-translator`, `python-dotenv`
  - `schedule` and `ollama` are listed only for the legacy `summarizer.py`; the current bot does not need them.

---

## 🔒 Security

- **Never commit your `.env`** — it holds your bot token. Keep `.env.example` as the shareable template.
- Anyone with your bot token can post to your channel; regenerate it via @BotFather if it leaks.

---

## 📄 License

Released under the MIT License. Match data © [TheSportsDB](https://www.thesportsdb.com); highlight videos © FIFA.
