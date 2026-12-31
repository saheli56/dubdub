"""Stateless player agent simulating the 3 fixed personas."""
import json
import re

from llm import call_llm, extract_json
from news import load_news

PERSONAS = {
    "sports_fan": {
        "full_topic": "sports",
        "miss_limit": 3,
        "description": "A casual sports fan who follows cricket, football, and other sports closely, and only skims other headlines.",
    },
    "entertainment_fan": {
        "full_topic": "entertainment",
        "miss_limit": 4,
        "description": "A pop-culture and film fan who reads entertainment stories closely, and only skims other headlines.",
    },
    "current_affairs_fan": {
        "full_topic": "current_affairs",
        "miss_limit": 6,
        "description": "A news reader who follows politics, business, and tech closely, and only skims other headlines.",
    },
}


def _visible_news_context(articles: list[dict], full_topic: str) -> str:
    lines = []
    for a in articles:
        if a["topic"] == full_topic:
            lines.append(f"[FULL - {a['topic']}] {a['title']}: {a.get('summary', '')}")
        else:
            lines.append(f"[HEADLINE - {a['topic']}] {a['title']}")
    return "\n".join(lines)


def play_as_persona(puzzle: dict, persona_name: str, articles: list[dict]) -> dict:
    cfg = PERSONAS[persona_name]
    news_ctx = _visible_news_context(articles, cfg["full_topic"])

    # Prefer own-topic clues first, matching natural reader behavior
    ordered_words = sorted(
        puzzle["words"],
        key=lambda w: (0 if w["topic"] == cfg["full_topic"] else 1, w["id"]),
    )

    clues_payload = [
        {
            "id": w["id"],
            "clue": w["clue"],
            "length": len(w["answer"]),
            "topic": w["topic"],
        }
        for w in ordered_words
    ]

    prompt = f"""You are playing a daily news crossword as: {cfg['description']}

You have NO memory of past puzzles and you must NOT invent facts outside the news you saw below.
For each clue, provide your single best uppercase A-Z guess of the exact length, or "" if you don't know it.

News you read today:
{news_ctx}

Clues (in the order you attempt them):
{json.dumps(clues_payload, indent=2)}

Return ONLY a JSON object mapping each clue id to your guess string (uppercase A-Z or "").
"""

    raw = call_llm(prompt, temperature=0.2)
    guesses = extract_json(raw) if raw else {}

    attempts = []
    streak = 0
    solved = set()
    gave_up = False
    miss_limit = cfg["miss_limit"]

    for w in ordered_words:
        if streak >= miss_limit:
            gave_up = True
            break
        raw_guess = str(guesses.get(w["id"], "")).strip()
        guess = re.sub(r"[^A-Z]", "", raw_guess.upper()) if raw_guess else ""
        attempts.append({"word": w["id"], "guess": guess})
        if guess == w["answer"]:
            solved.add(w["id"])
            streak = 0
        else:
            streak += 1

    if streak >= miss_limit:
        gave_up = True

    return {
        "persona": persona_name,
        "attempts": attempts,
        "gave_up": gave_up,
        "words_solved": len(solved),
    }


def run_all_personas(puzzle: dict) -> list[dict]:
    articles = load_news(puzzle["news_date"])
    return [play_as_persona(puzzle, name, articles) for name in PERSONAS]
