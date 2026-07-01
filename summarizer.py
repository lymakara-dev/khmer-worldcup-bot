"""Summarize text in English using a LOCAL model via Ollama (free, offline)."""
import ollama
import config

_client = ollama.Client(host=config.OLLAMA_HOST)

PROMPT = (
    "You are a sports news editor. Summarize the following FIFA news item in "
    "2 to 3 short, clear English sentences. Keep names, teams, scores and dates "
    "accurate. Do not add opinions or information that is not present.\n\n"
    "TITLE: {title}\n\nCONTENT: {body}\n\nSummary:"
)


def summarize(title: str, body: str) -> str:
    body = (body or title).strip()
    prompt = PROMPT.format(title=title, body=body[:4000])
    resp = _client.chat(
        model=config.OLLAMA_MODEL,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0.2},
    )
    return resp["message"]["content"].strip()


if __name__ == "__main__":
    demo = summarize(
        "Example: Host nation announces stadium plans",
        "The federation confirmed three new venues will be ready ahead of the tournament.",
    )
    print(demo)
