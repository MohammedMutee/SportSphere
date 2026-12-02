"""Thin wrapper around the LLM providers.

Every AI feature calls `ask_text` / `ask_json`. Providers are tried in order (a "chain"):
if the first one fails (quota, timeout, bad key) the next one is tried. If all fail, these
return None and the feature uses its rule-based fallback. So the app never breaks because of AI.

Providers:
  gemini    -> Google Gemini REST API, free tier (GEMINI_API_KEY)
  nvidia    -> NVIDIA NIM (build.nvidia.com), OpenAI-style chat API, free credits (NVIDIA_API_KEY)
  anthropic -> Claude via the official `anthropic` SDK (ANTHROPIC_API_KEY)

AI_PROVIDER is a comma list, e.g. "gemini,nvidia". "none" = rules only.
"""
import json
import logging
import re

import requests
from flask import current_app, g, has_request_context

log = logging.getLogger(__name__)
_anthropic_client = None
KNOWN = ("gemini", "nvidia", "anthropic")


def providers() -> list:
    """Configured providers, in the order they are tried."""
    raw = current_app.config["AI_PROVIDER"]
    return [p.strip() for p in raw.split(",") if p.strip() in KNOWN]


def provider() -> str:
    """The provider that answered the last AI call in this request (else the primary one)."""
    if has_request_context() and g.get("ai_provider_used"):
        return g.ai_provider_used
    chain = providers()
    return chain[0] if chain else "none"


def is_enabled() -> bool:
    return bool(providers())


def _call_anthropic(system: str, messages: list, max_tokens: int) -> str:
    global _anthropic_client
    import anthropic

    if _anthropic_client is None:
        _anthropic_client = anthropic.Anthropic(
            timeout=current_app.config["AI_TIMEOUT_SECONDS"], max_retries=1
        )
    response = _anthropic_client.beta.messages.create(
        model=current_app.config["ANTHROPIC_MODEL"],
        max_tokens=max_tokens,
        system=system,
        messages=messages,
        # Short, simple tasks: low effort keeps answers fast and cheap.
        output_config={"effort": "low"},
        # If the model declines on a safety false-positive, let the API retry on a fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        return ""
    return "".join(block.text for block in response.content if block.type == "text").strip()


def _call_gemini(system: str, messages: list, max_tokens: int) -> str:
    cfg = current_app.config
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{cfg['GEMINI_MODEL']}:generateContent"
    contents = [
        {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
        for m in messages
    ]
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": contents,
        "generationConfig": {
            "maxOutputTokens": max_tokens,
            "temperature": 0.7,
            # Our tasks are short; skipping "thinking" makes replies ~3x faster.
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }
    r = requests.post(
        url,
        headers={"x-goog-api-key": cfg["GEMINI_API_KEY"]},
        json=body,
        timeout=cfg["AI_TIMEOUT_SECONDS"],
    )
    r.raise_for_status()
    parts = r.json()["candidates"][0]["content"].get("parts", [])
    return "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()


def _call_nvidia(system: str, messages: list, max_tokens: int) -> str:
    cfg = current_app.config
    r = requests.post(
        "https://integrate.api.nvidia.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {cfg['NVIDIA_API_KEY']}"},
        json={
            "model": cfg["NVIDIA_MODEL"],
            "max_tokens": max_tokens,
            "temperature": 0.7,
            "messages": [{"role": "system", "content": system}, *messages],
        },
        timeout=cfg["AI_TIMEOUT_SECONDS"],
    )
    r.raise_for_status()
    return (r.json()["choices"][0]["message"].get("content") or "").strip()


_CALLERS = {"gemini": _call_gemini, "nvidia": _call_nvidia, "anthropic": _call_anthropic}


def ask_text(system: str, prompt: str | None = None, messages: list | None = None, max_tokens: int = 1024):
    """Return the model's text, or None if AI is off / every provider failed."""
    msgs = messages or [{"role": "user", "content": prompt or ""}]
    for name in providers():
        try:
            text = _CALLERS[name](system, msgs, max_tokens)
        except Exception as exc:  # network, quota, bad key... try the next provider
            log.warning("AI call failed (%s): %s", name, exc)
            continue
        if text:
            if has_request_context():
                g.ai_provider_used = name
            return text
    return None


def ask_json(system: str, prompt: str, max_tokens: int = 1024):
    """Ask for JSON and parse it. Returns dict/list or None."""
    text = ask_text(system + "\nRespond with ONLY valid JSON. No markdown, no explanation.", prompt, max_tokens=max_tokens)
    if not text:
        return None
    match = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
    try:
        return json.loads(match.group(1) if match else text)
    except (json.JSONDecodeError, AttributeError):
        log.warning("AI returned non-JSON: %s", text[:200])
        return None
