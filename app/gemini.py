"""Small Gemini client: tries each configured model, never exposes the key."""
import os
import ssl
import time

import httpx

URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
DEFAULT_MODELS = "gemini-3.5-flash-lite,gemini-3.6-flash"
PAUSES = (0, 2, 5, 8)
MAX_SECONDS = 75


class AIUnavailable(Exception):
    """code is 'ai_not_configured', 'ai_limit' or 'ai_down'."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def generate(system: str, contents: list, tools: list) -> dict:
    """Return the model's message exactly as sent: its signatures are needed on the next turn."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise AIUnavailable("ai_not_configured")
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": contents,
        "tools": [{"functionDeclarations": tools}],
        "toolConfig": {"functionCallingConfig": {"mode": "ANY"}},
        "generationConfig": {"thinkingConfig": {"thinkingLevel": "low"}},
    }
    failure = "ai_down"
    models = [m.strip() for m in os.getenv("GEMINI_MODELS", DEFAULT_MODELS).split(",") if m.strip()]
    give_up = time.monotonic() + MAX_SECONDS
    with httpx.Client(verify=ssl.create_default_context(), timeout=httpx.Timeout(25, connect=10)) as client:
        # Overloads are short: switch model at once, then wait a little and go round again.
        for pause in PAUSES:
            time.sleep(pause)
            for model in list(models):
                if time.monotonic() > give_up:
                    raise AIUnavailable(failure)
                try:
                    response = client.post(URL.format(model), headers={"x-goog-api-key": key}, json=body)
                except httpx.HTTPError:
                    continue
                if response.status_code == 200:
                    candidate = (response.json().get("candidates") or [{}])[0]
                    message = candidate.get("content") or {}
                    if message.get("parts"):
                        return {"role": "model", **message}
                elif response.status_code == 429:
                    failure = "ai_limit"
                elif response.status_code < 500:
                    models.remove(model)
    raise AIUnavailable(failure)
