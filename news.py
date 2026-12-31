"""Fetch and cache dated daily news articles using Google News RSS."""
import json
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote_plus

import feedparser

DATA_DIR = Path("data/news")

TOPIC_QUERIES = {
    "sports": "cricket OR football OR tennis OR sports",
    "entertainment": "movie OR bollywood OR hollywood OR music OR celebrity",
    "current_affairs": "politics OR economy OR business OR technology",
    "other": "science OR weather OR lifestyle OR travel",
}


def _fetch_rss(query: str, news_date: str, limit: int = 8) -> list[dict]:
    next_day = (datetime.strptime(news_date, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
    dated_query = f"({query}) after:{news_date} before:{next_day}"
    url = f"https://news.google.com/rss/search?q={quote_plus(dated_query)}&hl=en-IN&gl=IN&ceid=IN:en"
    feed = feedparser.parse(url)
    items = []
    for entry in feed.entries[:limit]:
        title = (entry.get("title") or "").strip()
        link = (entry.get("link") or "").strip()
        summary = (entry.get("summary") or title).strip()
        if not title or not link.startswith("http"):
            continue
        items.append({
            "title": title,
            "url": link,
            "published_date": news_date,
            "summary": summary,
        })
    return items


def fetch_news(news_date: str, force: bool = False) -> list[dict]:
    """Return cached or freshly fetched news articles for a single YYYY-MM-DD."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = DATA_DIR / f"{news_date}.json"
    if cache_path.exists() and not force:
        return json.loads(cache_path.read_text(encoding="utf-8"))

    articles = []
    seen_titles = set()
    for topic, query in TOPIC_QUERIES.items():
        for item in _fetch_rss(query, news_date):
            key = item["title"].lower()
            if key in seen_titles:
                continue
            seen_titles.add(key)
            item["topic"] = topic
            articles.append(item)

    cache_path.write_text(json.dumps(articles, indent=2, ensure_ascii=False), encoding="utf-8")
    return articles


def load_news(news_date: str) -> list[dict]:
    cache_path = DATA_DIR / f"{news_date}.json"
    if not cache_path.exists():
        return fetch_news(news_date)
    return json.loads(cache_path.read_text(encoding="utf-8"))
