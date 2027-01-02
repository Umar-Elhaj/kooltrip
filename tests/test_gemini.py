"""The AI service is often overloaded: the client must switch model and try again."""
import httpx
import pytest

from app import gemini

GOOD = {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}


def answer(monkeypatch, *codes):
    remaining, used = list(codes), []

    def fake(self, url, **kwargs):
        used.append("lite" if "lite" in url else "backup")
        code = remaining.pop(0) if len(remaining) > 1 else remaining[0]
        if code == "timeout":
            raise httpx.ReadTimeout("slow")
        return httpx.Response(code, json=GOOD if code == 200 else {})
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.delenv("GEMINI_MODELS", raising=False)
    monkeypatch.setattr(gemini, "PAUSES", (0, 0, 0))
    monkeypatch.setattr(httpx.Client, "post", fake)
    return used


def test_overload_switches_model_then_goes_round_again(monkeypatch):
    used = answer(monkeypatch, 503, "timeout", 503, 200)
    assert gemini.generate("s", [], [])["parts"] == [{"text": "ok"}]
    assert used == ["lite", "backup", "lite", "backup"]


@pytest.mark.parametrize("code, expected", [(503, "ai_down"), (429, "ai_limit"), (403, "ai_down")])
def test_lasting_failure_gives_a_clear_code(monkeypatch, code, expected):
    used = answer(monkeypatch, code)
    with pytest.raises(gemini.AIUnavailable) as error:
        gemini.generate("s", [], [])
    assert error.value.code == expected
    assert len(used) == (2 if code == 403 else 6)
