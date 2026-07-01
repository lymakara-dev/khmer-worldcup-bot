"""Send messages to a Telegram channel using the Bot API (free, no SDK needed)."""
import requests
import config

TELEGRAM_LIMIT = 4096
CAPTION_LIMIT = 1024


def _split(text: str, size: int = TELEGRAM_LIMIT):
    while text:
        yield text[:size]
        text = text[size:]


def _require_config():
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHANNEL_ID:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHANNEL_ID in your .env")


def send_photo(photo_url: str, caption: str = "") -> bool:
    """Send a photo (by URL) with an HTML caption. Falls back to a text
    message if Telegram can't fetch/accept the image."""
    _require_config()
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendPhoto"
    resp = requests.post(
        url,
        data={
            "chat_id": config.TELEGRAM_CHANNEL_ID,
            "photo": photo_url,
            "caption": caption[:CAPTION_LIMIT],
            "parse_mode": "HTML",
        },
        timeout=30,
    )
    if resp.status_code == 200:
        return True
    print("Telegram sendPhoto error:", resp.status_code, resp.text)
    # Image rejected (bad URL, too big, etc.) — still deliver the details.
    return send_message(caption)


def send_message(text: str) -> bool:
    _require_config()
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    ok = True
    for part in _split(text):
        resp = requests.post(
            url,
            data={
                "chat_id": config.TELEGRAM_CHANNEL_ID,
                "text": part,
                "parse_mode": "HTML",
                "disable_web_page_preview": False,
            },
            timeout=30,
        )
        if resp.status_code != 200:
            print("Telegram error:", resp.status_code, resp.text)
            ok = False
    return ok


if __name__ == "__main__":
    print("Sent:", send_message("✅ Test message from your FIFA → Khmer bot."))
