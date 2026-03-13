import json
import logging
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "config"

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
DISCORD_CHANNEL_ID = int(os.getenv("DISCORD_CHANNEL_ID", "0"))
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

BRIEFING_HOUR = 8  # 8 AM ET
FLAG_THRESHOLD_MINOR = 3.0  # >3% = colored emoji
FLAG_THRESHOLD_MAJOR = 5.0  # >5% = alert + explanation

logger = logging.getLogger(__name__)

ALL_NEWS_CATEGORIES = ("local", "state", "federal", "international")
CATEGORY_MAX_PER_FEED = {"local": 3, "state": 2, "federal": 2, "international": 2}
CATEGORY_LABELS = {
    "local": "LOCAL (Loudoun/NoVA)",
    "state": "VIRGINIA",
    "federal": "FEDERAL/NATIONAL",
    "international": "INTERNATIONAL",
}


def load_preferences():
    path = CONFIG_DIR / "preferences.json"
    try:
        with open(path) as f:
            data = json.load(f)
    except FileNotFoundError:
        return {"news_categories": list(ALL_NEWS_CATEGORIES)}
    except (json.JSONDecodeError, ValueError):
        logger.warning("Invalid preferences.json, using defaults")
        return {"news_categories": list(ALL_NEWS_CATEGORIES)}

    categories = data.get("news_categories")
    if not isinstance(categories, list):
        logger.warning("news_categories is not a list, using defaults")
        return {"news_categories": list(ALL_NEWS_CATEGORIES)}

    valid = []
    for cat in categories:
        if cat in ALL_NEWS_CATEGORIES:
            valid.append(cat)
        else:
            logger.warning("Unknown news category: %s", cat)

    return {"news_categories": valid}


def load_tickers():
    with open(CONFIG_DIR / "tickers.json") as f:
        return json.load(f)


def save_tickers(data):
    with open(CONFIG_DIR / "tickers.json", "w") as f:
        json.dump(data, f, indent=2)


def load_feeds():
    with open(CONFIG_DIR / "rss_feeds.json") as f:
        return json.load(f)
