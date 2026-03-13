import logging
from datetime import datetime, timedelta
from time import mktime

import feedparser

from src.config import load_feeds, ALL_NEWS_CATEGORIES, CATEGORY_MAX_PER_FEED

logger = logging.getLogger(__name__)


def fetch_feed(url, max_items=5, max_age_hours=24):
    try:
        feed = feedparser.parse(url)
    except Exception:
        logger.warning("Failed to fetch feed: %s", url)
        return []

    items = []
    has_dates = any(e.get("published_parsed") for e in feed.entries)
    cutoff = datetime.now() - timedelta(hours=max_age_hours)

    for entry in feed.entries:
        published_parsed = entry.get("published_parsed")
        published_dt = None
        if published_parsed:
            published_dt = datetime.fromtimestamp(mktime(published_parsed))
            if has_dates and published_dt < cutoff:
                continue

        items.append({
            "title": entry.get("title", "No title"),
            "link": entry.get("link", ""),
            "published": entry.get("published"),
        })
        if len(items) >= max_items:
            break

    return items


def deduplicate_headlines(headlines):
    seen = set()
    unique = []
    for h in headlines:
        key = h["title"].strip().lower()
        if key not in seen:
            seen.add(key)
            unique.append(h)
    return unique


def fetch_category(category, max_per_feed=3):
    feeds = load_feeds()
    if category not in feeds:
        return {"headlines": [], "sources": []}

    all_headlines = []
    sources = []

    for feed_config in feeds[category]:
        name = feed_config["name"]
        url = feed_config["url"]
        items = fetch_feed(url, max_items=max_per_feed)
        for item in items:
            item["source"] = name
        all_headlines.extend(items)
        sources.append({
            "name": name,
            "status": "ok" if items else "error",
            "count": len(items),
        })

    all_headlines = deduplicate_headlines(all_headlines)
    return {"headlines": all_headlines, "sources": sources}


def fetch_all_news(categories=None):
    if categories is None:
        categories = ALL_NEWS_CATEGORIES
    return {
        cat: fetch_category(cat, max_per_feed=CATEGORY_MAX_PER_FEED.get(cat, 2))
        for cat in categories
    }


def format_news_section(title, headlines):
    if not headlines:
        return f"**{title}**\nNo headlines available.\n"
    lines = [f"**{title}**"]
    for h in headlines:
        source = h.get("source", "")
        prefix = f"[{source}] " if source else ""
        lines.append(f"  {prefix}[{h['title']}]({h['link']})")
    return "\n".join(lines)
