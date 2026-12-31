"""Creator agent: turns one day's news + strategy.json into a valid 9x9 crossword."""
import json
import re
from pathlib import Path

from grid import build_grid
from llm import call_llm, extract_json
from news import load_news

STRATEGY_PATH = Path("strategy.json")

SYSTEM_PROMPT = """You are a crossword creator for dubdub, a fun daily mobile puzzle app.
Extract crossword candidate answers and clues STRICTLY from the provided news articles.
Rules:
- Answer must be a single word, uppercase A-Z only, length 3 to 9 letters.
- Clue must NOT contain the answer word (even as a substring).
- Every candidate must reference a real article index from the input list.
- Return ONLY a valid JSON array."""


def load_strategy() -> dict:
    return json.loads(STRATEGY_PATH.read_text(encoding="utf-8"))


def save_strategy(strategy: dict) -> None:
    STRATEGY_PATH.write_text(json.dumps(strategy, indent=2), encoding="utf-8")


def _build_candidates_prompt(articles: list[dict], strategy: dict) -> str:
    article_lines = []
    for i, a in enumerate(articles):
        article_lines.append(
            f"[{i}] ({a['topic']}) {a['title']} — {a.get('summary', '')[:240]}"
        )
    return f"""Generate 22 to 28 distinct crossword candidate words from these articles.

Target topic distribution (for the final 8 words):
{json.dumps(strategy['topic_targets'], indent=2)}

Clue difficulty per topic:
{json.dumps(strategy['clue_difficulty'], indent=2)}

Style guidance learned from prior rounds:
{strategy.get('clue_style', '')}

Articles:
{chr(10).join(article_lines)}

Return JSON list where each item has:
- "article_index": integer index from above
- "answer": uppercase A-Z word (3-9 letters)
- "clue": short, accurate crossword clue (must not contain the answer)
- "topic": one of sports, entertainment, current_affairs, other
"""


def _filter_candidates(raw_items: list[dict], articles: list[dict], news_date: str) -> list[dict]:
    valid_topics = {"sports", "entertainment", "current_affairs", "other"}
    out = []
    seen = set()
    for item in raw_items:
        idx = item.get("article_index")
        if not isinstance(idx, int) or not (0 <= idx < len(articles)):
            continue
        ans = re.sub(r"[^A-Z]", "", str(item.get("answer", "")).upper())
        clue = str(item.get("clue", "")).strip()
        topic = item.get("topic", articles[idx]["topic"])
        if topic not in valid_topics:
            topic = articles[idx]["topic"]
        if not (3 <= len(ans) <= 9) or not clue or ans in seen:
            continue
        # Match check_puzzle.py rule: answer must not appear inside clue letters
        if ans.lower() in re.sub(r"[^a-z]", "", clue.lower()):
            continue
        seen.add(ans)
        art = articles[idx]
        out.append({
            "answer": ans,
            "clue": clue,
            "topic": topic,
            "source": {
                "title": art["title"],
                "url": art["url"],
                "published_date": news_date,
            },
        })
    return out


def create_puzzle(puzzle_id: str, news_date: str, strategy: dict | None = None) -> dict:
    """Create a validated puzzle dict (without 'plays' yet)."""
    if strategy is None:
        strategy = load_strategy()
    articles = load_news(news_date)
    if len(articles) < 4:
        raise RuntimeError(f"Not enough news articles cached for {news_date}: found {len(articles)}")

    last_err = None
    for attempt in range(1, 4):
        prompt = _build_candidates_prompt(articles, strategy)
        raw = call_llm(prompt, system=SYSTEM_PROMPT, temperature=0.4 + 0.1 * attempt)
        try:
            items = extract_json(raw)
        except Exception as exc:
            last_err = exc
            continue

        candidates = _filter_candidates(items, articles, news_date)
        built = build_grid(candidates)
        if built is not None:
            grid_rows, words = built
            return {
                "puzzle_id": puzzle_id,
                "news_date": news_date,
                "grid": grid_rows,
                "words": words,
                "plays": [],
            }
        last_err = RuntimeError(f"Grid builder could not place 8 connected words from {len(candidates)} candidates")

    raise RuntimeError(f"Failed to create valid puzzle for {news_date}: {last_err}")
