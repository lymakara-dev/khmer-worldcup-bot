"""
Translate text to Khmer (km) using deep-translator's free Google backend.
No API key needed. Handles Google's ~5000-char limit by chunking.

Want it 100% offline instead? Replace translate() with a call to your local
Ollama model asking it to translate to Khmer. Quality will usually be lower,
but it removes the external dependency.
"""
from deep_translator import GoogleTranslator
import config

MAX_CHUNK = 4500


def _chunk(text: str, size: int = MAX_CHUNK):
    words = text.split(" ")
    chunk, length = [], 0
    for w in words:
        if length + len(w) + 1 > size and chunk:
            yield " ".join(chunk)
            chunk, length = [], 0
        chunk.append(w)
        length += len(w) + 1
    if chunk:
        yield " ".join(chunk)


def translate(text: str, target: str = None) -> str:
    target = target or config.TARGET_LANG
    if not text.strip():
        return ""
    translator = GoogleTranslator(source="auto", target=target)
    parts = [translator.translate(c) for c in _chunk(text)]
    return " ".join(p for p in parts if p)


if __name__ == "__main__":
    print(translate("The match ended in a draw after a dramatic second half."))
