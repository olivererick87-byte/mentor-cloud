"""Proxy opcional para OpenAI, Anthropic e Gemini. A chave nunca é gravada em disco."""

from __future__ import annotations

import httpx

DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-latest",
    "gemini": "gemini-2.0-flash",
}


class LLMError(Exception):
    pass


def test_connection(provider: str, api_key: str, model: str | None = None) -> dict:
    provider = (provider or "").lower().strip()
    model = model or DEFAULT_MODELS.get(provider, "")
    try:
        text = complete(
            provider,
            api_key,
            model,
            system="Responda com exatamente: ok",
            messages=[{"role": "user", "content": "ping"}],
            max_tokens=16,
            timeout=25,
        )
        return {"ok": True, "model": model, "sample": (text or "")[:80]}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "model": model, "error": str(exc)}


def complete(
    provider: str,
    api_key: str,
    model: str,
    system: str,
    messages: list[dict],
    max_tokens: int = 2200,
    timeout: float = 60,
) -> str:
    if not api_key or not api_key.strip():
        raise LLMError("Chave de API vazia.")
    provider = provider.lower().strip()
    if provider == "openai":
        return _openai(api_key, model or DEFAULT_MODELS["openai"], system, messages, max_tokens, timeout)
    if provider == "anthropic":
        return _anthropic(api_key, model or DEFAULT_MODELS["anthropic"], system, messages, max_tokens, timeout)
    if provider == "gemini":
        return _gemini(api_key, model or DEFAULT_MODELS["gemini"], system, messages, max_tokens, timeout)
    raise LLMError(f"Provedor não suportado: {provider}. Use openai, anthropic ou gemini.")


def _openai(api_key, model, system, messages, max_tokens, timeout) -> str:
    payload = {
        "model": model,
        "temperature": 0.4,
        "max_tokens": max_tokens,
        "messages": [{"role": "system", "content": system}]
        + [{"role": m["role"], "content": m["content"]} for m in messages if m["role"] in ("user", "assistant")],
    }
    with httpx.Client(timeout=timeout) as client:
        r = client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=payload,
        )
    if r.status_code >= 400:
        raise LLMError(_err("OpenAI", r))
    data = r.json()
    return data["choices"][0]["message"]["content"]


def _anthropic(api_key, model, system, messages, max_tokens, timeout) -> str:
    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "temperature": 0.4,
        "system": system,
        "messages": [{"role": m["role"], "content": m["content"]} for m in messages if m["role"] in ("user", "assistant")],
    }
    with httpx.Client(timeout=timeout) as client:
        r = client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            json=payload,
        )
    if r.status_code >= 400:
        raise LLMError(_err("Anthropic", r))
    data = r.json()
    parts = data.get("content") or []
    return "".join(p.get("text", "") for p in parts if p.get("type") == "text")


def _gemini(api_key, model, system, messages, max_tokens, timeout) -> str:
    contents = []
    for m in messages:
        if m["role"] not in ("user", "assistant"):
            continue
        role = "user" if m["role"] == "user" else "model"
        contents.append({"role": role, "parts": [{"text": m["content"]}]})
    payload = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": contents or [{"role": "user", "parts": [{"text": "Olá"}]}],
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": max_tokens},
    }
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        f"?key={api_key}"
    )
    with httpx.Client(timeout=timeout) as client:
        r = client.post(url, json=payload)
    if r.status_code >= 400:
        raise LLMError(_err("Gemini", r))
    data = r.json()
    cands = data.get("candidates") or []
    if not cands:
        raise LLMError("Gemini não devolveu candidatos. Verifique a chave e o modelo.")
    parts = (((cands[0] or {}).get("content") or {}).get("parts")) or []
    return "".join(p.get("text", "") for p in parts)


def _err(name: str, response: httpx.Response) -> str:
    body = response.text[:400]
    return f"{name} HTTP {response.status_code}: {body}"
