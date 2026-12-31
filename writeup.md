# Crossword Engine — One-Page Write-Up

## 1. Key Choices
- **News ingestion:** Google News RSS with date filtering (`data/news/YYYY-MM-DD.json`) — free, no key required, cached per day so reruns are reproducible.
- **Grid builder:** Deterministic backtracking solver (`grid.py`) rather than asking an LLM to output grid coordinates. Guarantees exactly 9×9, 8 connected words, no accidental parallel runs, and standard numbering (`1A`, `1D`, ...).
- **LLM layer:** Pluggable Gemini / OpenAI helper (`llm.py`) used only for semantic tasks: extracting grounded clues, simulating the 3 personas, and reflecting on play outcomes.
- **Learning state:** Persisted, human-readable `strategy.json` (`topic_targets`, `clue_difficulty`, `clue_style`) updated automatically after each round with full history in `output/improvement_log.json`.

## 2. What I Rejected
- **LLM-generated grids:** Too unreliable for strict connectivity, numbering, and 8-word constraints.
- **Opaque weight updates / RL:** Overkill for 5 rounds; explicit, interpretable parameter updates make the learning auditable.
- **Web UI:** Not requested; a clean CLI keeps the project focused and reproducible.

## 3. What the Creator Learned
*(Fill in from `output/improvement_log.json` after running `python main.py train`.)*

## 4. Did It Improve?
*(Paste round 1–5 persona scores vs. the 5–6/8 target, plus final-1..3 scores.)*

## 5. Where the Player Is Unlike a Real Person
- **No letter-crossing deduction:** Our player solves clues from the news context rather than incrementally filling intersecting letters on the grid.
- **Fixed clue ordering:** Attempts own-topic clues first, then alphabetical id, instead of jumping around strategically.
- **LLM prior knowledge:** The underlying model may know general-world words or associations that a real reader wouldn't get from a headline alone.
- **Binary fatigue:** Quits strictly at 3/4/6 consecutive misses with no partial confidence or guessing strategy.
