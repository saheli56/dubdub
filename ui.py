"""Tiny stdlib web server for the crossword viewer (no extra dependencies).

Usage:
    python ui.py
Then open http://127.0.0.1:8000 in your browser.
"""
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent.resolve()


def _list_puzzles() -> list[dict]:
    files = []
    for rel in sorted(ROOT.glob("output/final-*.json")):
        files.append({"label": rel.stem, "path": str(rel.relative_to(ROOT)).replace("\\", "/")})
    for rel in sorted(ROOT.glob("output/rounds/round-*.json")):
        files.append({"label": rel.stem, "path": str(rel.relative_to(ROOT)).replace("\\", "/")})
    sample = ROOT / "sample_puzzle.json"
    if sample.exists():
        files.append({"label": "sample_puzzle", "path": "sample_puzzle.json"})
    return files


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self.path = "/viewer.html"
            return super().do_GET()
        if self.path == "/api/index":
            log_path = ROOT / "output" / "improvement_log.json"
            strategy_path = ROOT / "strategy.json"
            news_dir = ROOT / "data" / "news"
            log = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else []
            strategy = json.loads(strategy_path.read_text(encoding="utf-8")) if strategy_path.exists() else {}
            news_dates = sorted(p.stem for p in news_dir.glob("*.json")) if news_dir.exists() else []
            payload = {
                "puzzles": _list_puzzles(),
                "log": log,
                "strategy": strategy,
                "news_dates": news_dates,
            }
            body = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return super().do_GET()

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    host = "0.0.0.0" if os.getenv("PORT") else "127.0.0.1"
    port = int(os.getenv("PORT", "8000"))
    print(f"Crossword viewer running at http://{host}:{port}  (Ctrl+C to stop)")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
