"""Central configuration. Reads from a .env file (see .env.example)."""
import os
from dotenv import load_dotenv

load_dotenv()

# --- Telegram ---
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
# Channel can be "@yourchannelname" (public) or a numeric id like "-1001234567890"
TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "")

# --- Match data source (TheSportsDB, free) ---
# Free public test key is "3". Get your own free key at thesportsdb.com if needed.
SPORTSDB_KEY = os.getenv("SPORTSDB_KEY", "3")
# FIFA World Cup league id on TheSportsDB.
FIFA_LEAGUE_ID = os.getenv("FIFA_LEAGUE_ID", "4429")
# Season used for the standings table.
SEASON = os.getenv("SEASON", "2026")

# --- Display ---
# Timezone used to show kickoff times and to decide what counts as "today".
LOCAL_TZ = os.getenv("LOCAL_TZ", "Asia/Phnom_Penh")
# Human-friendly label shown next to kickoff times.
LOCAL_TZ_LABEL = os.getenv("LOCAL_TZ_LABEL", "ម៉ោងនៅកម្ពុជា")
# How many upcoming fixtures to list per digest.
MAX_UPCOMING = int(os.getenv("MAX_UPCOMING", "8"))
# Translate free-text notes (e.g. "win on penalties") to Khmer via Google.
# Khmer labels/dates are always shown regardless of this setting.
INCLUDE_KHMER = os.getenv("INCLUDE_KHMER", "true").lower() in ("1", "true", "yes")
# Target language for translation. 'km' = Khmer.
TARGET_LANG = os.getenv("TARGET_LANG", "km")

# --- Behaviour ---
# Minutes between runs when using --loop mode
RUN_INTERVAL_MINUTES = int(os.getenv("RUN_INTERVAL_MINUTES", "60"))
# File that remembers the last digest we sent (so --loop doesn't repeat it)
SEEN_FILE = os.getenv("SEEN_FILE", "seen.json")
