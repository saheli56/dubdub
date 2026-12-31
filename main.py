"""CLI for the self-improving daily news crossword engine.

Examples:
    python main.py fetch --dates 2026-12-23 2026-12-24 2026-12-25 2026-12-26 2026-12-27
    python main.py train --dates 2026-12-23 2026-12-24 2026-12-25 2026-12-26 2026-12-27
    python main.py final --dates 2026-12-28 2026-12-29 2026-12-30
"""
import argparse
import json
from pathlib import Path

from creator import create_puzzle, load_strategy, save_strategy
from improver import reflect_and_update
from news import fetch_news
from player import run_all_personas

ROUNDS_DIR = Path("output/rounds")
OUTPUT_DIR = Path("output")


def cmd_fetch(dates: list[str], force: bool) -> None:
    for d in dates:
        articles = fetch_news(d, force=force)
        print(f"Fetched {len(articles)} articles for {d}")


def cmd_train(dates: list[str]) -> None:
    ROUNDS_DIR.mkdir(parents=True, exist_ok=True)
    strategy = load_strategy()

    for idx, news_date in enumerate(dates, start=1):
        print(f"\n=== Round {idx}/{len(dates)} ({news_date}) ===")
        puzzle = create_puzzle(f"round-{idx}", news_date, strategy)
        puzzle["plays"] = run_all_personas(puzzle)

        out_path = ROUNDS_DIR / f"round-{idx}.json"
        out_path.write_text(json.dumps(puzzle, indent=2, ensure_ascii=False), encoding="utf-8")

        scores = {p["persona"]: p["words_solved"] for p in puzzle["plays"]}
        print(f"Scores: {scores} -> saved {out_path}")

        strategy = reflect_and_update(idx, puzzle, strategy)
        save_strategy(strategy)
        print(f"Updated strategy.json and output/improvement_log.json")


def cmd_final(dates: list[str]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    strategy = load_strategy()
    print(f"Using frozen strategy from round {strategy.get('round_completed', 0)}")

    for idx, news_date in enumerate(dates, start=1):
        puzzle_id = f"final-{idx}"
        print(f"\n=== Generating {puzzle_id} ({news_date}) ===")
        puzzle = create_puzzle(puzzle_id, news_date, strategy)
        puzzle["plays"] = run_all_personas(puzzle)

        out_path = OUTPUT_DIR / f"{puzzle_id}.json"
        out_path.write_text(json.dumps(puzzle, indent=2, ensure_ascii=False), encoding="utf-8")
        scores = {p["persona"]: p["words_solved"] for p in puzzle["plays"]}
        print(f"Scores: {scores} -> saved {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Self-improving daily news crossword engine")
    sub = parser.add_subparsers(dest="command", required=True)

    p_fetch = sub.add_parser("fetch", help="Fetch and cache daily news via Google News RSS")
    p_fetch.add_argument("--dates", nargs="+", required=True, help="Dates in YYYY-MM-DD")
    p_fetch.add_argument("--force", action="store_true", help="Refetch even if cached")

    p_train = sub.add_parser("train", help="Run the 5-round autonomous self-improvement loop")
    p_train.add_argument("--dates", nargs="+", required=True, help="5 training dates in YYYY-MM-DD")

    p_final = sub.add_parser("final", help="Generate final-1..3 puzzles on unseen dates")
    p_final.add_argument("--dates", nargs="+", required=True, help="3 unseen dates in YYYY-MM-DD")

    args = parser.parse_args()
    if args.command == "fetch":
        cmd_fetch(args.dates, args.force)
    elif args.command == "train":
        cmd_train(args.dates)
    elif args.command == "final":
        cmd_final(args.dates)


if __name__ == "__main__":
    main()
