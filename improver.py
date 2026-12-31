"""Self-improvement reflector: updates strategy.json and appends to improvement_log.json."""
import json
from pathlib import Path

from llm import call_llm, extract_json

LOG_PATH = Path("output/improvement_log.json")
TARGET_MIN, TARGET_MAX = 5, 6


def reflect_and_update(round_num: int, puzzle: dict, strategy: dict) -> dict:
    """Analyze persona outcomes for one round, update strategy in-place, and log."""
    scores = {p["persona"]: p["words_solved"] for p in puzzle["plays"]}
    gave_up = {p["persona"]: p["gave_up"] for p in puzzle["plays"]}

    # Build a compact summary of misses by topic (no peeking at player internals)
    words_by_id = {w["id"]: w for w in puzzle["words"]}
    topic_counts = {}
    for w in puzzle["words"]:
        topic_counts[w["topic"]] = topic_counts.get(w["topic"], 0) + 1

    play_summary = []
    for p in puzzle["plays"]:
        missed_topics = [
            words_by_id[a["word"]]["topic"]
            for a in p["attempts"]
            if a["guess"] != words_by_id[a["word"]]["answer"]
        ]
        play_summary.append({
            "persona": p["persona"],
            "words_solved": p["words_solved"],
            "gave_up": p["gave_up"],
            "missed_topics": missed_topics,
        })

    prompt = f"""You are improving a crossword creator agent.
Goal: EVERY persona should solve {TARGET_MIN} or {TARGET_MAX} out of 8 words.
- Fewer than {TARGET_MIN}: puzzle is too hard for that persona.
- More than {TARGET_MAX}: puzzle is too easy for that persona.

Current strategy:
{json.dumps(strategy, indent=2)}

Round {round_num} results ({puzzle['news_date']}):
Topic counts in puzzle: {json.dumps(topic_counts)}
Persona plays:
{json.dumps(play_summary, indent=2)}

Return ONLY a JSON object with:
- "diagnosis": 1-2 sentence explanation of what happened
- "topic_targets": updated counts for sports, entertainment, current_affairs, other (MUST sum to 8)
- "clue_difficulty": updated map with values "easy", "medium", or "hard"
- "clue_style": updated 1-2 sentence clue-writing rule for the next round
- "change_summary": short bullet-free summary of what changed
"""

    raw = call_llm(prompt, temperature=0.2)
    update = extract_json(raw)

    new_targets = update.get("topic_targets", strategy["topic_targets"])
    if sum(new_targets.values()) == 8:
        strategy["topic_targets"] = new_targets
    if isinstance(update.get("clue_difficulty"), dict):
        strategy["clue_difficulty"] = update["clue_difficulty"]
    if update.get("clue_style"):
        strategy["clue_style"] = str(update["clue_style"]).strip()
    strategy["round_completed"] = round_num
    strategy.setdefault("notes", []).append(update.get("change_summary", ""))

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    log = json.loads(LOG_PATH.read_text(encoding="utf-8")) if LOG_PATH.exists() else []
    log.append({
        "round": round_num,
        "news_date": puzzle["news_date"],
        "scores": scores,
        "gave_up": gave_up,
        "diagnosis": update.get("diagnosis", ""),
        "changes": update.get("change_summary", ""),
        "strategy_after": {
            "topic_targets": strategy["topic_targets"],
            "clue_difficulty": strategy["clue_difficulty"],
        },
    })
    LOG_PATH.write_text(json.dumps(log, indent=2), encoding="utf-8")
    return strategy
