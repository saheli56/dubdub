# Self-Improving News Crossword Engine (dubdub Assignment)

Minimal Python CLI that turns one day's real news into a valid **9×9, 8-word connected crossword**, plays it with **3 fixed personas**, and autonomously improves its own strategy across **5 rounds** toward **5–6/8 solved per persona**.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Add GEMINI_API_KEY (primary) and GROQ_API_KEY (automatic fallback) to .env
```

## Live Viewer

Deployed at: `https://dubdub.onrender.com/`

Run locally:
```bash
python ui.py
```

## Run

1. **Fetch & cache news** (free Google News RSS, no API key needed):
   ```bash
   python main.py fetch --dates 2026-12-23 2026-12-24 2026-12-25 2026-12-26 2026-12-27 2026-12-28 2026-12-29 2026-12-30
   ```

2. **Run all 5 self-improvement rounds (single command, zero manual edits):**
   ```bash
   python main.py train --dates 2026-12-23 2026-12-24 2026-12-25 2026-12-26 2026-12-27
   ```
   Outputs `output/rounds/round-1.json` .. `round-5.json`, updates `strategy.json`, and writes `output/improvement_log.json`.

3. **Run frozen final creator on 3 unseen days (including the day before submission):**
   ```bash
   python main.py final --dates 2026-12-28 2026-12-29 2026-12-30
   ```
   Outputs `output/final-1.json`, `output/final-2.json`, and `output/final-3.json`.

4. **Validate every generated puzzle:**
   ```bash
   python check_puzzle.py output/rounds/round-*.json output/final-*.json
   ```
