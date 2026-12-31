"""Minimal pluggable LLM helper: Gemini primary with automatic Groq fallback."""
import json
import os
import re
from dotenv import load_dotenv

load_dotenv()


def _call_gemini(prompt: str, system: str, temperature: float) -> str:
    from google import genai

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set")
    client = genai.Client(api_key=api_key)
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    full_prompt = f"{system}\n\n{prompt}".strip() if system else prompt
    resp = client.models.generate_content(
        model=model,
        contents=full_prompt,
        config={"temperature": temperature},
    )
    text = (resp.text or "").strip()
    if not text:
        raise RuntimeError("Empty response from Gemini")
    return text


def _call_groq(prompt: str, system: str, temperature: float) -> str:
    from groq import Groq

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY not set")
    client = Groq(api_key=api_key)
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
    )
    text = (resp.choices[0].message.content or "").strip()
    if not text:
        raise RuntimeError("Empty response from Groq")
    return text


def call_llm(prompt: str, system: str = "", temperature: float = 0.4) -> str:
    """Try Gemini first; automatically fall back to Groq on any error/quota limit."""
    errors = []
    if os.getenv("GEMINI_API_KEY", "").strip():
        try:
            return _call_gemini(prompt, system, temperature)
        except Exception as exc:
            errors.append(f"Gemini: {exc}")
            print(f"[llm] Gemini failed ({exc}); falling back to Groq...")

    if os.getenv("GROQ_API_KEY", "").strip():
        try:
            return _call_groq(prompt, system, temperature)
        except Exception as exc:
            errors.append(f"Groq: {exc}")

    if not errors:
        raise RuntimeError("No API keys found. Set GEMINI_API_KEY and/or GROQ_API_KEY in .env.")
    raise RuntimeError("All LLM providers failed: " + " | ".join(errors))


def extract_json(text: str):
    """Parse JSON from an LLM response, stripping markdown code fences if present."""
    cleaned = text.strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if m:
        cleaned = m.group(1).strip()
    return json.loads(cleaned)
