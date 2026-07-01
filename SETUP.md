# 🛠️ Full Setup Guide

This walks you through setting up the **FIFA World Cup → Telegram Bot** from scratch — from installing Python to running it automatically in the background. No prior experience with Telegram bots required.

**Estimated time:** ~10 minutes.

---

## Table of contents

1. [Prerequisites](#1-prerequisites)
2. [Get the code & install dependencies](#2-get-the-code--install-dependencies)
3. [Create your Telegram bot](#3-create-your-telegram-bot)
4. [Create a channel & add the bot](#4-create-a-channel--add-the-bot)
5. [Find your channel ID](#5-find-your-channel-id)
6. [Configure the bot (`.env`)](#6-configure-the-bot-env)
7. [Test everything](#7-test-everything)
8. [Run it](#8-run-it)
9. [Run it automatically (Linux / systemd)](#9-run-it-automatically-linux--systemd)
10. [Run it automatically (cron / other platforms)](#10-run-it-automatically-cron--other-platforms)
11. [Optional: full standings with a personal API key](#11-optional-full-standings-with-a-personal-api-key)
12. [Troubleshooting](#12-troubleshooting)
13. [Upgrading & maintenance](#13-upgrading--maintenance)

---

## 1. Prerequisites

You need:

- **Python 3.9 or newer** — check with:
  ```bash
  python3 --version
  ```
  If it's missing or too old:
  - **Ubuntu/Debian:** `sudo apt update && sudo apt install python3 python3-pip python3-venv`
  - **macOS:** `brew install python`
  - **Windows:** install from [python.org](https://www.python.org/downloads/) and tick *"Add Python to PATH"*.
- A **Telegram account**.
- Internet access (the bot calls TheSportsDB, YouTube, and the Telegram API).

---

## 2. Get the code & install dependencies

Open a terminal in the project folder (the one containing `main.py`).

**Recommended — use a virtual environment** so dependencies stay isolated:

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

> 💡 Every time you open a new terminal to run the bot, re-activate the venv with `source venv/bin/activate` first.

If you prefer not to use a venv, just run `pip install -r requirements.txt` directly.

---

## 3. Create your Telegram bot

1. Open Telegram and search for **[@BotFather](https://t.me/BotFather)** (the official bot — look for the blue verified checkmark).
2. Send `/newbot`.
3. Choose a **name** (display name, e.g. `FIFA World Cup Updates`).
4. Choose a **username** — it must end in `bot` (e.g. `my_fifa_wc_bot`).
5. BotFather replies with a **token** that looks like:
   ```
   123456789:AAExxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```
   **Copy it and keep it secret** — this is your `TELEGRAM_BOT_TOKEN`.

---

## 4. Create a channel & add the bot

1. In Telegram, create a **new Channel** (New Message → New Channel).
2. Make it **Public** (easiest) and give it a username, e.g. `myfifachannel`.
   → Your channel ID is then simply `@myfifachannel`.
3. Open the channel → **Administrators** → **Add Administrator** → search for your bot's username → add it.
4. Grant it at least the **Post Messages** permission. ✅

> A bot **cannot** post to a channel unless it is an **administrator** of that channel.

---

## 5. Find your channel ID

**Public channel:** just use `@yourchannelname` — you're done.

**Private channel** (no username): you need the numeric ID, which looks like `-1001234567890`.

1. Post any message in your channel.
2. Forward that message to **[@userinfobot](https://t.me/userinfobot)** (or [@getidsbot](https://t.me/getidsbot)).
3. It replies with the channel's numeric ID. Use that as `TELEGRAM_CHANNEL_ID`.

---

## 6. Configure the bot (`.env`)

Copy the template and edit it:

```bash
cp .env.example .env
nano .env          # or open it in any text editor
```

Fill in the two required values:

```ini
TELEGRAM_BOT_TOKEN=123456789:AAExxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TELEGRAM_CHANNEL_ID=@myfifachannel
```

Then adjust the display options if you like (all optional — sensible defaults are provided):

```ini
LOCAL_TZ=Asia/Phnom_Penh          # your IANA timezone, e.g. Europe/London
LOCAL_TZ_LABEL=ម៉ោងនៅកម្ពុជា       # label shown next to kickoff times
MAX_UPCOMING=8                    # how many upcoming fixtures to list
INCLUDE_KHMER=true                # translate free-text notes to Khmer
RUN_INTERVAL_MINUTES=60           # how often --loop mode checks for changes
```

> 🌍 Find your timezone name in the [IANA timezone list](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones) (the "TZ identifier" column, e.g. `America/New_York`, `Europe/Paris`, `Asia/Bangkok`).

> ⚠️ **Keep `.env` private.** It contains your bot token. Never commit it to git or share it.

---

## 7. Test everything

Run these checks in order — each one isolates a different part of the pipeline:

```bash
# a) Can the bot reach Telegram and post to your channel?
python main.py --test
#    → You should see a "✅ Test message" appear in your channel.

# b) Can it fetch match data?
python fifa_matches.py
#    → Prints finished results and upcoming fixtures in the terminal.

# c) Do the standings load?
python standings.py
#    → Prints the group table (may be sparse on the free key — see step 11).

# d) Build the FULL digest without posting:
python main.py --dry
#    → Prints the exact header + cards that would be sent.
```

If step **(a)** fails, jump to [Troubleshooting](#12-troubleshooting) — it's almost always the token or channel ID.

---

## 8. Run it

Once the tests pass, post a real digest:

```bash
python main.py            # build and post one digest
```

Other modes:

```bash
python main.py --loop     # keep running; re-checks every RUN_INTERVAL_MINUTES
python main.py --force    # post even if nothing changed since last time
python main.py --dry      # preview only, never posts
```

### About `seen.json`

The bot writes a fingerprint of the last digest to `seen.json`. On the next run, if results and fixtures are unchanged, it **skips posting** so your channel isn't spammed. To force a fresh post, either add `--force` or delete `seen.json`.

---

## 9. Run it automatically (Linux / systemd)

To have the bot post updates continuously in the background, use a **systemd user service**. This runs `main.py --loop` whenever you're logged in, restarts on failure, and posts only when data changes.

**1. Create the service file** at `~/.config/systemd/user/fifa-bot.service`:

```ini
[Unit]
Description=FIFA World Cup -> Telegram bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
Environment=PYTHONUNBUFFERED=1
WorkingDirectory=/ABSOLUTE/PATH/TO/your/project
ExecStart=/usr/bin/python3 main.py --loop
Restart=on-failure
RestartSec=30

[Install]
WantedBy=default.target
```

> 🔧 Replace `WorkingDirectory` with your actual project path (run `pwd` inside the folder to get it).
> If you use a **virtual environment**, point `ExecStart` at its Python, e.g.
> `ExecStart=/ABSOLUTE/PATH/TO/your/project/venv/bin/python3 main.py --loop`.

**2. Enable and start it:**

```bash
systemctl --user daemon-reload
systemctl --user enable --now fifa-bot.service
```

**3. Manage it:**

```bash
systemctl --user status fifa-bot.service     # is it running?
systemctl --user restart fifa-bot.service    # after editing code or .env
systemctl --user stop fifa-bot.service       # pause auto-posting
journalctl --user -u fifa-bot.service -f     # watch live logs
```

**4. (Optional) Keep it running after you log out.** By default a user service only runs while you're logged in. To keep it alive 24/7 (e.g. on a server):

```bash
sudo loginctl enable-linger $USER
```

---

## 10. Run it automatically (cron / other platforms)

Prefer a periodic one-shot instead of a long-running loop? Use **cron** (Linux/macOS). This runs `main.py` on a schedule; the `seen.json` fingerprint prevents duplicate posts.

```bash
crontab -e
```

Add a line to run every 30 minutes (adjust the path and Python binary):

```cron
*/30 * * * * cd /ABSOLUTE/PATH/TO/your/project && /usr/bin/python3 main.py >> bot.log 2>&1
```

**Windows:** use **Task Scheduler** → *Create Basic Task* → trigger *Daily / repeat every N minutes* → action *Start a program* → `python.exe` with argument `main.py` and *Start in* set to your project folder.

---

## 11. Optional: full standings with a personal API key

The free public TheSportsDB key (`3`) only returns a handful of standings rows (group leaders). To get **complete group tables**:

1. Create a free account at **[thesportsdb.com](https://www.thesportsdb.com)** and get your API key.
2. Add it to `.env`:
   ```ini
   SPORTSDB_KEY=your_personal_key
   ```
3. Restart the bot (`systemctl --user restart fifa-bot.service` or just re-run `main.py`).

A personal key also returns more finished matches, giving you a fuller results section.

---

## 12. Troubleshooting

| Symptom | Cause & fix |
| --- | --- |
| `Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHANNEL_ID in your .env` | `.env` is missing or the values are blank. Re-check [step 6](#6-configure-the-bot-env). |
| `Telegram error: 401 Unauthorized` | Wrong or revoked bot token. Copy it again from @BotFather. |
| `Telegram error: 400 ... chat not found` | Wrong `TELEGRAM_CHANNEL_ID`. For private channels use the numeric `-100...` id ([step 5](#5-find-your-channel-id)). |
| `Telegram error: 403 ... bot is not a member` / `not enough rights` | The bot isn't an **admin** of the channel, or lacks *Post Messages*. Re-do [step 4](#4-create-a-channel--add-the-bot). |
| "No change since last post — skipping." | Working as intended — data hasn't changed. Use `--force` to post anyway. |
| Standings are nearly empty | You're on the free key `3`. See [step 11](#11-optional-full-standings-with-a-personal-api-key). |
| `ModuleNotFoundError` | Dependencies not installed, or your venv isn't activated. Run `pip install -r requirements.txt`. |
| `ZoneInfoNotFoundError` | Invalid `LOCAL_TZ`. Use an exact IANA name (e.g. `Europe/London`). On minimal Linux, install `tzdata` (`pip install tzdata`). |
| No highlight videos appear | FIFA may not have published the highlight yet — the bot retries misses on the next run. |
| Bot posts nothing at all | Run `python main.py --dry` to confirm data is being built, then `python main.py --test` to confirm posting works. |

To see detailed errors, run the bot directly in the terminal (not as a service) — it prints the exact Telegram API response on failure.

---

## 13. Upgrading & maintenance

- **After editing code or `.env`:** restart the service — `systemctl --user restart fifa-bot.service`.
- **Force the next post:** delete `seen.json` or run with `--force`.
- **Update dependencies:** `pip install --upgrade -r requirements.txt`.
- **Change how often it posts:** edit `RUN_INTERVAL_MINUTES` in `.env` (loop mode) or your cron schedule.
- **Turn off Khmer note translation:** set `INCLUDE_KHMER=false` (Khmer labels, dates, and numerals still show).

---

Need more detail on what each file does or the available config options? See the **[README](README.md)**. 🎉
