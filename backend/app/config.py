"""Settings from environment variables, plus a tiny .env reader (no extra dependency).

The Gemini key is read from a `.env` file (project root or backend/) or from the real environment
(that is how Render supplies it). It is never hardcoded, never logged and never sent to the browser.
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_PLACEHOLDERS = {"", "your-key-here", "your_key_here", "paste-your-key-here", "changeme"}


def _load_env_file(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():  # utf-8-sig: Notepad adds a BOM
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name = name.removeprefix("export ").strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        elif " #" in value:  # trailing comment on an unquoted value
            value = value.split(" #", 1)[0].strip()
        if name and not os.environ.get(name):  # a real environment variable wins over the file
            os.environ[name] = value


for _path in (ROOT / ".env", ROOT / "backend" / ".env"):
    _load_env_file(_path)


def gemini_key() -> str | None:
    """The Gemini API key, or None when it is missing or still a placeholder."""
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        value = os.environ.get(name, "").strip()
        if value.lower() not in _PLACEHOLDERS:
            return value
    return None


def gemini_base() -> str:
    return os.environ.get("GEMINI_API_BASE", "https://generativelanguage.googleapis.com/v1beta").rstrip("/")


def gemini_models() -> list[str]:
    """Models to try, in order. Google retires model names from time to time, so we fall through the list
    when one is not found. Set GEMINI_MODEL to pin your own first choice."""
    chosen = os.environ.get("GEMINI_MODEL", "").strip()
    defaults = ["gemini-flash-latest", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-flash-lite-latest", "gemini-2.5-flash"]
    return list(dict.fromkeys(([chosen] if chosen else []) + defaults))


def ai_calls_per_hour() -> int:
    """Safety valve: the app has no sign-in yet, so cap how fast anyone can spend the free quota."""
    try:
        return max(1, int(os.environ.get("GLOWLAB_AI_CALLS_PER_HOUR", "40")))
    except ValueError:
        return 40
