import json
import re
import time

from google import genai
from google.genai import types

from app import config

_client = None


def get_client():
    """Gemini client ek hi baar banta hai, phir reuse hota hai."""
    global _client
    if _client is None:
        config.validate_config()
        _client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _client


def generate_text(prompt, system_instruction=None, temperature=0.7, retries=3):
    """Normal text jawab. Error par exponential backoff ke saath retry."""
    client = get_client()
    last_error = None

    for attempt in range(retries):
        try:
            response = client.models.generate_content(
                model=config.GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=temperature,
                ),
            )
            return (response.text or "").strip()
        except Exception as e:
            last_error = e
            wait = 2 ** attempt * 2  # 2s, 4s, 8s
            print(f"[llm] attempt {attempt + 1} failed: {e}. Retry in {wait}s")
            time.sleep(wait)

    raise RuntimeError(f"Gemini call fail ho gayi: {last_error}")


def _clean_json(text):
    """Agar model ```json ... ``` fences laga de to hata deta hai."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text


def generate_json(prompt, system_instruction=None, temperature=0.2, retries=3):
    """Structured jawab. Hamesha Python dict/list return karta hai."""
    client = get_client()
    last_error = None

    for attempt in range(retries):
        try:
            response = client.models.generate_content(
                model=config.GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=temperature,
                    response_mime_type="application/json",
                ),
            )
            return json.loads(_clean_json(response.text or ""))
        except Exception as e:
            last_error = e
            wait = 2 ** attempt * 2
            print(f"[llm] attempt {attempt + 1} failed: {e}. Retry in {wait}s")
            time.sleep(wait)

    raise RuntimeError(f"Gemini JSON call fail ho gayi: {last_error}")


# ---- runtime key override (added) ----
_orig_get_client = get_client
_client_cache = {}


def get_client():
    try:
        from app.services.secrets_store import get_secret

        key = get_secret("GEMINI_API_KEY")
    except Exception:
        key = None
    if not key:
        return _orig_get_client()
    c = _client_cache.get(key)
    if c is None:
        from google import genai

        _client_cache.clear()
        c = genai.Client(api_key=key)
        _client_cache[key] = c
    return c
