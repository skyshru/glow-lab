"""A small Gemini client (plain HTTPS, no SDK). This is the only file that talks to Google.

Swapping provider later means rewriting this one file: everything else asks for `generate_json()`.
"""

import json
import re
import threading
import time
import urllib.error
import urllib.request
from collections import deque

from .. import config


class GeminiError(Exception):
    """kind: no_key | auth | quota | rate_cap | unavailable | model_missing | blocked | bad_output | network | bad_request"""

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind
        self.message = message


_lock = threading.Lock()  # one call at a time: the free tier allows only a few requests per minute
_calls: deque[float] = deque()
_working_model: str | None = None


def configured() -> bool:
    return config.gemini_key() is not None


def current_model() -> str:
    return _working_model or config.gemini_models()[0]


def _scrub(text: str) -> str:
    key = config.gemini_key()
    return text.replace(key, "***") if key else text


def _post(model: str, body: dict, timeout: float) -> dict:
    key = config.gemini_key()
    req = urllib.request.Request(
        f"{config.gemini_base()}/models/{model}:generateContent",
        data=json.dumps(body).encode("utf-8"),
        # The key travels in a header, not the URL, so it cannot end up in access logs.
        headers={"Content-Type": "application/json", "x-goog-api-key": key or ""},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            err = json.loads(raw).get("error", {})
        except ValueError:
            err = {}
        message = _scrub(str(err.get("message") or raw or e.reason))[:300]
        retry = None
        if m := re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', raw):
            retry = float(m.group(1))
        if e.code == 429:
            exc = GeminiError("quota", "Gemini's free-tier limit was reached. Try again in a minute, or tomorrow if the daily limit is used up.")
            exc.retry_after = retry  # type: ignore[attr-defined]
            raise exc
        if e.code in (401, 403) or (e.code == 400 and re.search(r"api key|API_KEY", message, re.I)):
            raise GeminiError("auth", "Gemini rejected the API key. Check GEMINI_API_KEY in your .env file.")
        if e.code == 404:
            raise GeminiError("model_missing", f"Model {model} was not found.")
        if e.code >= 500:
            raise GeminiError("unavailable", "Gemini is busy right now. Try again shortly.")
        raise GeminiError("bad_request", f"Gemini could not process the request: {message}")
    except TimeoutError:
        raise GeminiError("unavailable", "Gemini took too long to answer. Try again shortly.")
    except (urllib.error.URLError, OSError) as e:
        if "timed out" in str(e).lower():
            raise GeminiError("unavailable", "Gemini took too long to answer. Try again shortly.")
        raise GeminiError("network", "Couldn't reach Gemini. Check your internet connection.")


def _text_of(data: dict) -> str:
    block = (data.get("promptFeedback") or {}).get("blockReason")
    if block:
        raise GeminiError("blocked", "Gemini declined to answer this request.")
    cands = data.get("candidates") or []
    if not cands:
        raise GeminiError("bad_output", "Gemini returned no answer.")
    cand = cands[0]
    if cand.get("finishReason") in ("SAFETY", "RECITATION", "PROHIBITED_CONTENT"):
        raise GeminiError("blocked", "Gemini declined to answer this request.")
    parts = (cand.get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    if cand.get("finishReason") == "MAX_TOKENS" and not text.strip().endswith(("}", "]")):
        raise GeminiError("bad_output", "Gemini's answer was cut off.")
    if not text.strip():
        raise GeminiError("bad_output", "Gemini returned an empty answer.")
    return text


def parse_json(text: str):
    """Models sometimes wrap JSON in ```json fences or add a sentence around it."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        return json.loads(text)
    except ValueError:
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except ValueError:
                pass
    raise GeminiError("bad_output", "Gemini's answer was not valid JSON.")


def generate_json(system: str, prompt: str, *, temperature: float = 0.2, max_tokens: int = 8192, timeout: float = 70) -> tuple[object, str]:
    """Ask Gemini for a JSON answer. Returns (parsed JSON, model used). Raises GeminiError."""
    global _working_model
    if not configured():
        raise GeminiError("no_key", "No Gemini API key is set.")
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens, "responseMimeType": "application/json"},
    }
    with _lock:
        now = time.time()
        while _calls and now - _calls[0] > 3600:
            _calls.popleft()
        if len(_calls) >= config.ai_calls_per_hour():
            raise GeminiError("rate_cap", "This app's hourly limit for AI calls was reached. Showing saved results instead.")
        _calls.append(now)

        models = [_working_model] + [m for m in config.gemini_models() if m != _working_model] if _working_model else config.gemini_models()
        last: GeminiError | None = None
        first_real: GeminiError | None = None  # the most useful error to show if every model fails
        for i, model in enumerate(models):
            # A slow or busy model should not hold the page for the full timeout when other models are waiting.
            per_try = timeout if i == len(models) - 1 else min(timeout, 25)
            for attempt in (1, 2):
                try:
                    data = _post(model, body, per_try)
                    out = parse_json(_text_of(data))
                    _working_model = model
                    return out, model
                except GeminiError as e:
                    last = e
                    if e.kind != "model_missing" and first_real is None:
                        first_real = e
                    wait = getattr(e, "retry_after", None)
                    if e.kind == "quota" and attempt == 1 and wait is not None and wait <= 10:
                        time.sleep(wait + 0.5)
                        continue
                    if e.kind == "bad_output" and attempt == 1:
                        time.sleep(1.5)
                        continue
                    break
            if last and last.kind in ("model_missing", "unavailable"):
                if last.kind == "model_missing" and model == _working_model:
                    _working_model = None
                continue  # this model is gone or busy: try the next model name
            break
        last = first_real or last
        assert last is not None
        raise last


def test_connection() -> dict:
    started = time.time()
    out, model = generate_json("Reply with JSON only.", 'Reply with exactly {"ok": true}.', max_tokens=256, timeout=45)
    return {"ok": True, "model": model, "seconds": round(time.time() - started, 1), "echo": out if isinstance(out, dict) else None}
