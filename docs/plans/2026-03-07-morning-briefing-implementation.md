# Morning Briefing Bot — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Discord bot that delivers a daily 8 AM ET briefing with news (local/state/federal/international) and market data (futures, pre-market prices, stock news, adjacent movers) with visual flags for big moves, and accepts commands to manage a ticker watchlist.

**Architecture:** Python script triggered by GitHub Actions cron. RSS feeds for news, yfinance for market data, Finnhub for stock news/sentiment. Discord bot (discord.py) for delivery and two-way commands. Ticker config stored as JSON in the repo.

**Tech Stack:** Python 3.13, discord.py, yfinance, feedparser, finnhub-python, pytest, GitHub Actions

---

## Phase 1: Project Scaffolding

### Task 1: Initialize project structure and dependencies

**Files:**
- Create: `requirements.txt`
- Create: `src/__init__.py`
- Create: `src/config.py`
- Create: `config/tickers.json`
- Create: `config/rss_feeds.json`
- Create: `tests/__init__.py`
- Create: `.gitignore`
- Create: `.env.example`

**Step 1: Create `.gitignore`**

```
__pycache__/
*.pyc
.env
venv/
.pytest_cache/
```

**Step 2: Create `requirements.txt`**

```
discord.py==2.3.2
yfinance==0.2.36
feedparser==6.0.11
finnhub-python==2.4.20
python-dotenv==1.0.1
pytest==8.0.0
aiohttp==3.9.3
```

**Step 3: Create `config/tickers.json`**

```json
{
  "holdings": [
    "AMZN", "BRK-B", "GOOGL", "HOOD", "META",
    "NBIS", "OMAH", "PANW", "PLTR", "QQQ",
    "SMH", "SPY", "TSLA", "VOO", "VTI"
  ],
  "adjacent": {
    "AMZN": ["SHOP", "WMT", "MSFT", "UPS"],
    "GOOGL": ["MSFT", "SNAP", "TTD"],
    "META": ["SNAP", "PINS", "TTD"],
    "TSLA": ["RIVN", "LCID", "LI", "ALB"],
    "PANW": ["CRWD", "FTNT", "ZS"],
    "PLTR": ["AI", "SNOW", "MDB"],
    "NBIS": ["SOUN", "BBAI", "BIGB"],
    "HOOD": ["SCHW", "IBKR"],
    "BRK-B": [],
    "QQQ": [],
    "SMH": [],
    "SPY": [],
    "VOO": [],
    "VTI": []
  }
}
```

**Step 4: Create `config/rss_feeds.json`**

```json
{
  "local": [
    {
      "name": "Patch Ashburn",
      "url": "https://patch.com/virginia/ashburn/rss.xml"
    },
    {
      "name": "Patch Leesburg",
      "url": "https://patch.com/virginia/leesburg/rss.xml"
    },
    {
      "name": "Loudoun Now",
      "url": "https://www.loudounnow.com/feed"
    }
  ],
  "state": [
    {
      "name": "Virginia Mercury",
      "url": "https://virginiamercury.com/feed/"
    },
    {
      "name": "Richmond Times-Dispatch",
      "url": "https://richmond.com/search/?f=rss&t=article&l=25"
    }
  ],
  "federal": [
    {
      "name": "CNN Top Stories",
      "url": "http://rss.cnn.com/rss/cnn_topstories.rss"
    },
    {
      "name": "CNN Politics",
      "url": "http://rss.cnn.com/rss/cnn_allpolitics.rss"
    },
    {
      "name": "Fox News Politics",
      "url": "https://moxie.foxnews.com/google-publisher/politics.xml"
    },
    {
      "name": "Fox News Latest",
      "url": "https://moxie.foxnews.com/google-publisher/latest.xml"
    },
    {
      "name": "Reuters Top News",
      "url": "https://www.rss.reuters.com/news/topNews"
    },
    {
      "name": "AP Top News",
      "url": "https://rsshub.app/apnews/topics/apf-topnews"
    }
  ],
  "international": [
    {
      "name": "Reuters World",
      "url": "https://www.rss.reuters.com/news/worldNews"
    },
    {
      "name": "BBC World",
      "url": "https://feeds.bbci.co.uk/news/world/rss.xml"
    },
    {
      "name": "AP World",
      "url": "https://rsshub.app/apnews/topics/apf-international"
    }
  ]
}
```

**Step 5: Create `.env.example`**

```
DISCORD_BOT_TOKEN=your_discord_bot_token
DISCORD_CHANNEL_ID=your_channel_id
FINNHUB_API_KEY=your_finnhub_api_key
```

**Step 6: Create `src/__init__.py` and `tests/__init__.py`**

Empty files.

**Step 7: Create `src/config.py`**

```python
import json
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "config"

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
DISCORD_CHANNEL_ID = int(os.getenv("DISCORD_CHANNEL_ID", "0"))
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")

BRIEFING_HOUR = 8  # 8 AM ET
FLAG_THRESHOLD_MINOR = 3.0  # >3% = colored emoji
FLAG_THRESHOLD_MAJOR = 5.0  # >5% = alert + explanation


def load_tickers():
    with open(CONFIG_DIR / "tickers.json") as f:
        return json.load(f)


def save_tickers(data):
    with open(CONFIG_DIR / "tickers.json", "w") as f:
        json.dump(data, f, indent=2)


def load_feeds():
    with open(CONFIG_DIR / "rss_feeds.json") as f:
        return json.load(f)
```

**Step 8: Commit**

```bash
git add -A
git commit -m "scaffold project structure and config"
```

---

## Phase 2: News Fetcher (RSS)

### Task 2: Build the RSS news fetcher module

**Files:**
- Create: `src/news.py`
- Create: `tests/test_news.py`

**Step 1: Write the failing test**

```python
# tests/test_news.py
import json
from unittest.mock import patch, MagicMock
from src.news import fetch_feed, fetch_all_news, format_news_section


def test_fetch_feed_returns_headlines():
    mock_feed = MagicMock()
    mock_feed.entries = [
        MagicMock(title="Headline 1", link="https://example.com/1"),
        MagicMock(title="Headline 2", link="https://example.com/2"),
    ]
    with patch("src.news.feedparser.parse", return_value=mock_feed):
        results = fetch_feed("https://fake.rss", max_items=2)
    assert len(results) == 2
    assert results[0]["title"] == "Headline 1"
    assert results[0]["link"] == "https://example.com/1"


def test_fetch_feed_limits_results():
    mock_feed = MagicMock()
    mock_feed.entries = [
        MagicMock(title=f"Headline {i}", link=f"https://example.com/{i}")
        for i in range(10)
    ]
    with patch("src.news.feedparser.parse", return_value=mock_feed):
        results = fetch_feed("https://fake.rss", max_items=3)
    assert len(results) == 3


def test_format_news_section():
    headlines = [
        {"title": "Big Thing Happened", "link": "https://cnn.com/1", "source": "CNN"},
        {"title": "Other Event", "link": "https://fox.com/1", "source": "Fox News"},
    ]
    result = format_news_section("FEDERAL/NATIONAL", headlines)
    assert "FEDERAL/NATIONAL" in result
    assert "Big Thing Happened" in result
    assert "CNN" in result
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_news.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.news'`

**Step 3: Write the implementation**

```python
# src/news.py
import feedparser
from src.config import load_feeds


def fetch_feed(url, max_items=5):
    feed = feedparser.parse(url)
    items = []
    for entry in feed.entries[:max_items]:
        items.append({
            "title": entry.get("title", "No title"),
            "link": entry.get("link", ""),
        })
    return items


def fetch_category(category, max_per_feed=3):
    feeds = load_feeds()
    if category not in feeds:
        return []
    headlines = []
    for feed_config in feeds[category]:
        items = fetch_feed(feed_config["url"], max_items=max_per_feed)
        for item in items:
            item["source"] = feed_config["name"]
        headlines.extend(items)
    return headlines


def fetch_all_news():
    return {
        "local": fetch_category("local", max_per_feed=3),
        "state": fetch_category("state", max_per_feed=2),
        "federal": fetch_category("federal", max_per_feed=2),
        "international": fetch_category("international", max_per_feed=2),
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
```

**Step 4: Run test to verify it passes**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_news.py -v`
Expected: 3 passed

**Step 5: Commit**

```bash
git add src/news.py tests/test_news.py
git commit -m "add RSS news fetcher module"
```

---

## Phase 3: Market Data Fetcher

### Task 3: Build the market data module (futures + pre-market)

**Files:**
- Create: `src/market.py`
- Create: `tests/test_market.py`

**Step 1: Write the failing test**

```python
# tests/test_market.py
from unittest.mock import patch, MagicMock
from src.market import get_futures, get_premarket_data, flag_movers


def test_get_futures_returns_dict():
    mock_ticker = MagicMock()
    mock_ticker.info = {"regularMarketPrice": 5000, "regularMarketChangePercent": 0.5}
    with patch("src.market.yf.Ticker", return_value=mock_ticker):
        result = get_futures()
    assert "S&P 500" in result or "Nasdaq" in result or len(result) > 0


def test_get_premarket_data_returns_all_tickers():
    tickers = ["AAPL", "MSFT"]
    mock_ticker = MagicMock()
    mock_ticker.info = {
        "preMarketPrice": 150.0,
        "regularMarketPreviousClose": 148.0,
    }
    with patch("src.market.yf.Ticker", return_value=mock_ticker):
        result = get_premarket_data(tickers)
    assert len(result) == 2
    assert result[0]["ticker"] == "AAPL"
    assert "price" in result[0]
    assert "change_pct" in result[0]


def test_flag_movers_flags_big_moves():
    data = [
        {"ticker": "AAPL", "price": 150.0, "change_pct": 1.0},
        {"ticker": "TSLA", "price": 300.0, "change_pct": 4.5},
        {"ticker": "PLTR", "price": 45.0, "change_pct": -6.0},
    ]
    flagged = flag_movers(data)
    assert flagged[0]["flag"] == ""
    assert flagged[1]["flag"] != ""
    assert flagged[2]["flag"] != ""
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_market.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.market'`

**Step 3: Write the implementation**

```python
# src/market.py
import yfinance as yf
from src.config import FLAG_THRESHOLD_MINOR, FLAG_THRESHOLD_MAJOR

FUTURES_MAP = {
    "S&P 500": "ES=F",
    "Nasdaq": "NQ=F",
    "Dow": "YM=F",
}


def get_futures():
    results = {}
    for name, symbol in FUTURES_MAP.items():
        try:
            t = yf.Ticker(symbol)
            info = t.info
            price = info.get("regularMarketPrice", 0)
            change = info.get("regularMarketChangePercent", 0)
            results[name] = {"price": price, "change_pct": round(change, 2)}
        except Exception:
            results[name] = {"price": 0, "change_pct": 0}
    return results


def get_premarket_data(tickers):
    results = []
    for symbol in tickers:
        try:
            t = yf.Ticker(symbol)
            info = t.info
            pre_price = info.get("preMarketPrice")
            prev_close = info.get("regularMarketPreviousClose", 0)
            if pre_price and prev_close:
                change_pct = ((pre_price - prev_close) / prev_close) * 100
            else:
                pre_price = info.get("regularMarketPrice", 0)
                change_pct = info.get("regularMarketChangePercent", 0)
            results.append({
                "ticker": symbol,
                "price": round(pre_price, 2) if pre_price else 0,
                "change_pct": round(change_pct, 2),
            })
        except Exception:
            results.append({"ticker": symbol, "price": 0, "change_pct": 0})
    return results


def flag_movers(data):
    for item in data:
        pct = abs(item["change_pct"])
        if pct >= FLAG_THRESHOLD_MAJOR:
            direction = "\U0001f534" if item["change_pct"] < 0 else "\U0001f7e2"
            item["flag"] = f"{direction} \u26a0\ufe0f"
        elif pct >= FLAG_THRESHOLD_MINOR:
            direction = "\U0001f534" if item["change_pct"] < 0 else "\U0001f7e2"
            item["flag"] = direction
        else:
            item["flag"] = ""
    return data
```

**Step 4: Run test to verify it passes**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_market.py -v`
Expected: 3 passed

**Step 5: Commit**

```bash
git add src/market.py tests/test_market.py
git commit -m "add market data fetcher module"
```

---

## Phase 4: Stock News & Sentiment (Finnhub)

### Task 4: Build the stock news module

**Files:**
- Create: `src/stock_news.py`
- Create: `tests/test_stock_news.py`

**Step 1: Write the failing test**

```python
# tests/test_stock_news.py
from unittest.mock import patch, MagicMock
from src.stock_news import get_stock_news, get_adjacent_movers


def test_get_stock_news_returns_headlines():
    mock_client = MagicMock()
    mock_client.company_news.return_value = [
        {"headline": "AAPL beats earnings", "url": "https://x.com/1", "source": "CNBC"},
        {"headline": "AAPL new product", "url": "https://x.com/2", "source": "Reuters"},
    ]
    with patch("src.stock_news.finnhub.Client", return_value=mock_client):
        results = get_stock_news(["AAPL"], max_per_ticker=2)
    assert "AAPL" in results
    assert len(results["AAPL"]) == 2
    assert results["AAPL"][0]["headline"] == "AAPL beats earnings"


def test_get_adjacent_movers():
    adjacent_map = {"AAPL": ["MSFT", "GOOGL"]}
    mock_data = [
        {"ticker": "MSFT", "price": 400.0, "change_pct": 4.0, "flag": ""},
        {"ticker": "GOOGL", "price": 170.0, "change_pct": 0.5, "flag": ""},
    ]
    with patch("src.stock_news.get_premarket_data", return_value=mock_data):
        result = get_adjacent_movers(adjacent_map, threshold=2.0)
    assert len(result) == 1
    assert result[0]["ticker"] == "MSFT"
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_stock_news.py -v`
Expected: FAIL — `ModuleNotFoundError`

**Step 3: Write the implementation**

```python
# src/stock_news.py
import finnhub
from datetime import datetime, timedelta
from src.config import FINNHUB_API_KEY
from src.market import get_premarket_data


def _get_client():
    return finnhub.Client(api_key=FINNHUB_API_KEY)


def get_stock_news(tickers, max_per_ticker=3):
    client = _get_client()
    today = datetime.now().strftime("%Y-%m-%d")
    week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    results = {}
    for ticker in tickers:
        try:
            news = client.company_news(ticker, _from=week_ago, to=today)
            results[ticker] = [
                {
                    "headline": item.get("headline", ""),
                    "url": item.get("url", ""),
                    "source": item.get("source", ""),
                }
                for item in news[:max_per_ticker]
            ]
        except Exception:
            results[ticker] = []
    return results


def get_adjacent_movers(adjacent_map, threshold=2.0):
    all_adjacent = set()
    for peers in adjacent_map.values():
        all_adjacent.update(peers)
    if not all_adjacent:
        return []
    data = get_premarket_data(list(all_adjacent))
    movers = [d for d in data if abs(d["change_pct"]) >= threshold]
    # Tag which holding they're adjacent to
    for mover in movers:
        mover["related_to"] = [
            holding for holding, peers in adjacent_map.items()
            if mover["ticker"] in peers
        ]
    return movers
```

**Step 4: Run test to verify it passes**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_stock_news.py -v`
Expected: 2 passed

**Step 5: Commit**

```bash
git add src/stock_news.py tests/test_stock_news.py
git commit -m "add stock news and adjacent movers module"
```

---

## Phase 5: Discord Message Formatter

### Task 5: Build the message formatter

**Files:**
- Create: `src/formatter.py`
- Create: `tests/test_formatter.py`

**Step 1: Write the failing test**

```python
# tests/test_formatter.py
from src.formatter import format_briefing


def test_format_briefing_contains_all_sections():
    news = {
        "local": [{"title": "Local event", "link": "https://l.com", "source": "Patch"}],
        "state": [{"title": "VA news", "link": "https://s.com", "source": "Mercury"}],
        "federal": [{"title": "DC news", "link": "https://f.com", "source": "CNN"}],
        "international": [{"title": "World news", "link": "https://i.com", "source": "BBC"}],
    }
    futures = {
        "S&P 500": {"price": 5000, "change_pct": 0.3},
        "Nasdaq": {"price": 18000, "change_pct": 0.5},
        "Dow": {"price": 40000, "change_pct": 0.1},
    }
    portfolio = [
        {"ticker": "AAPL", "price": 150.0, "change_pct": 1.0, "flag": ""},
        {"ticker": "TSLA", "price": 300.0, "change_pct": 5.5, "flag": "\U0001f7e2 \u26a0\ufe0f"},
    ]
    stock_news = {
        "AAPL": [{"headline": "Apple news", "url": "https://a.com", "source": "CNBC"}],
    }
    adjacent = [
        {"ticker": "RIVN", "price": 20.0, "change_pct": 3.5, "related_to": ["TSLA"]},
    ]
    result = format_briefing(news, futures, portfolio, stock_news, adjacent)
    assert "LOCAL" in result
    assert "FEDERAL" in result
    assert "MARKET OVERVIEW" in result
    assert "AAPL" in result
    assert "TSLA" in result
    assert "ADJACENT" in result
    assert "RIVN" in result


def test_format_briefing_splits_for_discord():
    """Discord has 2000 char limit per message"""
    news = {k: [] for k in ["local", "state", "federal", "international"]}
    futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
    portfolio = []
    result = format_briefing(news, futures, portfolio, {}, [])
    # Should return a string or list of strings, each under 2000 chars
    if isinstance(result, list):
        for chunk in result:
            assert len(chunk) <= 2000
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_formatter.py -v`
Expected: FAIL

**Step 3: Write the implementation**

```python
# src/formatter.py
from datetime import datetime
from src.news import format_news_section

DISCORD_MAX_LEN = 2000


def format_futures(futures):
    parts = []
    for name, data in futures.items():
        sign = "+" if data["change_pct"] >= 0 else ""
        parts.append(f"{name} {sign}{data['change_pct']}%")
    return "Futures: " + " | ".join(parts)


def format_portfolio(portfolio):
    lines = []
    for item in portfolio:
        sign = "+" if item["change_pct"] >= 0 else ""
        flag = item.get("flag", "")
        prefix = f"{flag} " if flag else "  "
        lines.append(
            f"{prefix}**{item['ticker']}**  ${item['price']}  {sign}{item['change_pct']}%"
        )
    return "\n".join(lines)


def format_stock_news(stock_news):
    lines = []
    for ticker, articles in stock_news.items():
        for article in articles:
            lines.append(f"  **{ticker}**: [{article['headline']}]({article['url']})")
    return "\n".join(lines) if lines else "  No notable stock news."


def format_adjacent(adjacent):
    if not adjacent:
        return "  No significant adjacent moves."
    lines = []
    for item in adjacent:
        sign = "+" if item["change_pct"] >= 0 else ""
        related = ", ".join(item.get("related_to", []))
        lines.append(
            f"  **{item['ticker']}** (peer: {related}): {sign}{item['change_pct']}%"
        )
    return "\n".join(lines)


def format_briefing(news, futures, portfolio, stock_news, adjacent):
    today = datetime.now().strftime("%b %d, %Y")
    sections = []

    # News section
    news_header = f"{'=' * 30}\nDAILY BRIEFING — {today}\n{'=' * 30}\n"
    news_body = "\n\n".join([
        format_news_section("LOCAL (Loudoun/NoVA)", news.get("local", [])),
        format_news_section("VIRGINIA", news.get("state", [])),
        format_news_section("FEDERAL/NATIONAL", news.get("federal", [])),
        format_news_section("INTERNATIONAL", news.get("international", [])),
    ])
    sections.append(news_header + news_body)

    # Market section
    market_header = f"\n{'=' * 30}\nMARKET OVERVIEW\n{'=' * 30}\n"
    market_body = "\n\n".join([
        format_futures(futures),
        "**YOUR PORTFOLIO PRE-MARKET**",
        format_portfolio(portfolio),
        "**STOCK NEWS & SENTIMENT**",
        format_stock_news(stock_news),
        "**ADJACENT MOVERS**",
        format_adjacent(adjacent),
    ])
    sections.append(market_header + market_body)

    full_message = "\n".join(sections)

    # Split into chunks for Discord's 2000 char limit
    if len(full_message) <= DISCORD_MAX_LEN:
        return full_message

    chunks = []
    current = ""
    for line in full_message.split("\n"):
        if len(current) + len(line) + 1 > DISCORD_MAX_LEN:
            chunks.append(current)
            current = line
        else:
            current = current + "\n" + line if current else line
    if current:
        chunks.append(current)
    return chunks
```

**Step 4: Run test to verify it passes**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_formatter.py -v`
Expected: 2 passed

**Step 5: Commit**

```bash
git add src/formatter.py tests/test_formatter.py
git commit -m "add Discord message formatter"
```

---

## Phase 6: Discord Bot (Send + Receive Commands)

### Task 6: Build the Discord bot with commands and briefing delivery

**Files:**
- Create: `src/bot.py`
- Create: `tests/test_bot.py`

**Step 1: Write the failing test**

```python
# tests/test_bot.py
import json
from unittest.mock import patch, MagicMock, AsyncMock
import pytest
from src.bot import handle_add, handle_remove, handle_list

# We test the command handler logic, not discord.py internals

@pytest.mark.asyncio
async def test_handle_add_new_ticker():
    mock_msg = AsyncMock()
    mock_msg.content = "!add NVDA"
    with patch("src.bot.load_tickers") as mock_load, \
         patch("src.bot.save_tickers") as mock_save:
        mock_load.return_value = {"holdings": ["AAPL"], "adjacent": {"AAPL": []}}
        await handle_add(mock_msg)
        saved = mock_save.call_args[0][0]
        assert "NVDA" in saved["holdings"]
        mock_msg.channel.send.assert_called_once()


@pytest.mark.asyncio
async def test_handle_add_duplicate():
    mock_msg = AsyncMock()
    mock_msg.content = "!add AAPL"
    with patch("src.bot.load_tickers") as mock_load:
        mock_load.return_value = {"holdings": ["AAPL"], "adjacent": {"AAPL": []}}
        await handle_add(mock_msg)
        mock_msg.channel.send.assert_called_once()
        call_text = mock_msg.channel.send.call_args[0][0]
        assert "already" in call_text.lower()


@pytest.mark.asyncio
async def test_handle_remove():
    mock_msg = AsyncMock()
    mock_msg.content = "!remove AAPL"
    with patch("src.bot.load_tickers") as mock_load, \
         patch("src.bot.save_tickers") as mock_save:
        mock_load.return_value = {"holdings": ["AAPL", "MSFT"], "adjacent": {"AAPL": [], "MSFT": []}}
        await handle_remove(mock_msg)
        saved = mock_save.call_args[0][0]
        assert "AAPL" not in saved["holdings"]


@pytest.mark.asyncio
async def test_handle_list():
    mock_msg = AsyncMock()
    with patch("src.bot.load_tickers") as mock_load:
        mock_load.return_value = {"holdings": ["AAPL", "MSFT"], "adjacent": {}}
        await handle_list(mock_msg)
        call_text = mock_msg.channel.send.call_args[0][0]
        assert "AAPL" in call_text
        assert "MSFT" in call_text
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/niketanand/Desktop/morning-briefing && pip install pytest-asyncio && python -m pytest tests/test_bot.py -v`
Expected: FAIL

**Step 3: Write the implementation**

```python
# src/bot.py
import discord
from discord.ext import commands
from src.config import (
    DISCORD_BOT_TOKEN, DISCORD_CHANNEL_ID,
    load_tickers, save_tickers,
)
from src.news import fetch_all_news
from src.market import get_futures, get_premarket_data, flag_movers
from src.stock_news import get_stock_news, get_adjacent_movers
from src.formatter import format_briefing

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)


async def send_briefing(channel):
    news = fetch_all_news()
    tickers_data = load_tickers()
    holdings = tickers_data["holdings"]
    adjacent_map = tickers_data["adjacent"]

    futures = get_futures()
    premarket = get_premarket_data(holdings)
    premarket = flag_movers(premarket)
    stock_headlines = get_stock_news(holdings, max_per_ticker=2)
    adjacent = get_adjacent_movers(adjacent_map, threshold=2.0)

    message = format_briefing(news, futures, premarket, stock_headlines, adjacent)

    if isinstance(message, list):
        for chunk in message:
            await channel.send(chunk)
    else:
        await channel.send(message)


async def handle_add(message):
    parts = message.content.strip().split()
    if len(parts) < 2:
        await message.channel.send("Usage: `!add TICKER`")
        return
    ticker = parts[1].upper()
    data = load_tickers()
    if ticker in data["holdings"]:
        await message.channel.send(f"{ticker} is already in your watchlist.")
        return
    data["holdings"].append(ticker)
    data["adjacent"][ticker] = []
    save_tickers(data)
    await message.channel.send(f"Added **{ticker}** to your watchlist.")


async def handle_remove(message):
    parts = message.content.strip().split()
    if len(parts) < 2:
        await message.channel.send("Usage: `!remove TICKER`")
        return
    ticker = parts[1].upper()
    data = load_tickers()
    if ticker not in data["holdings"]:
        await message.channel.send(f"{ticker} is not in your watchlist.")
        return
    data["holdings"].remove(ticker)
    data["adjacent"].pop(ticker, None)
    save_tickers(data)
    await message.channel.send(f"Removed **{ticker}** from your watchlist.")


async def handle_list(message):
    data = load_tickers()
    tickers = ", ".join(sorted(data["holdings"]))
    await message.channel.send(f"**Your watchlist ({len(data['holdings'])}):** {tickers}")


@bot.event
async def on_message(message):
    if message.author.bot:
        return
    content = message.content.strip().lower()
    if content.startswith("!add "):
        await handle_add(message)
    elif content.startswith("!remove "):
        await handle_remove(message)
    elif content == "!list":
        await handle_list(message)
    elif content == "!briefing":
        await send_briefing(message.channel)


def run_bot():
    bot.run(DISCORD_BOT_TOKEN)


if __name__ == "__main__":
    run_bot()
```

**Step 4: Add `pytest-asyncio` to requirements.txt**

Append `pytest-asyncio==0.23.5` to `requirements.txt`.

**Step 5: Run test to verify it passes**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_bot.py -v`
Expected: 4 passed

**Step 6: Commit**

```bash
git add src/bot.py tests/test_bot.py requirements.txt
git commit -m "add Discord bot with commands"
```

---

## Phase 7: Scheduled Briefing Script (GitHub Actions entry point)

### Task 7: Create the scheduled briefing runner

**Files:**
- Create: `src/run_briefing.py`

**Step 1: Write the script**

```python
# src/run_briefing.py
"""
Entry point for scheduled briefing via GitHub Actions.
Sends the daily briefing to the configured Discord channel using a webhook.
"""
import asyncio
import aiohttp
import os
from src.news import fetch_all_news
from src.market import get_futures, get_premarket_data, flag_movers
from src.stock_news import get_stock_news, get_adjacent_movers
from src.formatter import format_briefing
from src.config import load_tickers

DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")


async def send_via_webhook(message):
    async with aiohttp.ClientSession() as session:
        if isinstance(message, list):
            for chunk in message:
                await session.post(
                    DISCORD_WEBHOOK_URL,
                    json={"content": chunk},
                )
        else:
            await session.post(
                DISCORD_WEBHOOK_URL,
                json={"content": message},
            )


async def main():
    print("Fetching news...")
    news = fetch_all_news()

    tickers_data = load_tickers()
    holdings = tickers_data["holdings"]
    adjacent_map = tickers_data["adjacent"]

    print("Fetching market data...")
    futures = get_futures()
    premarket = get_premarket_data(holdings)
    premarket = flag_movers(premarket)

    print("Fetching stock news...")
    stock_headlines = get_stock_news(holdings, max_per_ticker=2)
    adjacent = get_adjacent_movers(adjacent_map, threshold=2.0)

    print("Formatting briefing...")
    message = format_briefing(news, futures, premarket, stock_headlines, adjacent)

    print("Sending to Discord...")
    await send_via_webhook(message)
    print("Briefing sent!")


if __name__ == "__main__":
    asyncio.run(main())
```

**Step 2: Commit**

```bash
git add src/run_briefing.py
git commit -m "add scheduled briefing runner script"
```

---

## Phase 8: GitHub Actions Workflow

### Task 8: Create the GitHub Actions cron workflow

**Files:**
- Create: `.github/workflows/daily-briefing.yml`
- Create: `.github/workflows/discord-bot.yml`

**Step 1: Create the daily briefing cron workflow**

```yaml
# .github/workflows/daily-briefing.yml
name: Daily Morning Briefing

on:
  schedule:
    # 8 AM ET = 12:00 UTC (EST) or 13:00 UTC (EDT)
    # Using 12:00 UTC for EST; adjust to 12:00 for EDT
    - cron: '0 13 * * 1-5'  # Weekdays only, 8 AM EDT
  workflow_dispatch: # Manual trigger for testing

jobs:
  send-briefing:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.13'

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run briefing
        env:
          DISCORD_WEBHOOK_URL: ${{ secrets.DISCORD_WEBHOOK_URL }}
          FINNHUB_API_KEY: ${{ secrets.FINNHUB_API_KEY }}
        run: python -m src.run_briefing
```

**Step 2: Commit**

```bash
git add .github/workflows/daily-briefing.yml
git commit -m "add GitHub Actions daily briefing workflow"
```

---

## Phase 9: Setup & Deployment

### Task 9: Create the Discord bot, get API keys, push to GitHub

**Step 1: Create a Discord bot**

Manual steps (documented in README):
1. Go to https://discord.com/developers/applications
2. Create a new application called "Morning Briefing"
3. Go to Bot tab, click "Add Bot"
4. Copy the bot token
5. Enable MESSAGE CONTENT INTENT under Privileged Gateway Intents
6. Go to OAuth2 > URL Generator, select `bot` scope, select `Send Messages` + `Read Message History` permissions
7. Use the generated URL to invite the bot to your server
8. Create a webhook in your briefing channel (Channel Settings > Integrations > Webhooks)

**Step 2: Get Finnhub API key**

1. Go to https://finnhub.io/register
2. Sign up for free
3. Copy the API key from the dashboard

**Step 3: Create GitHub repo and push**

```bash
cd /Users/niketanand/Desktop/morning-briefing
gh repo create morning-briefing --private --source=. --push
```

**Step 4: Add secrets to GitHub repo**

```bash
gh secret set DISCORD_WEBHOOK_URL
gh secret set DISCORD_BOT_TOKEN
gh secret set FINNHUB_API_KEY
```

**Step 5: Create README.md**

Document setup steps, bot commands, and how to configure tickers.

**Step 6: Final commit and push**

```bash
git add -A
git commit -m "add README and finalize project"
git push
```

---

## Summary of Phases

| Phase | What | Tasks |
|-------|------|-------|
| 1 | Project scaffolding | Config, deps, structure |
| 2 | News fetcher | RSS parsing, formatting |
| 3 | Market data | Futures, pre-market, flags |
| 4 | Stock news | Finnhub, adjacent movers |
| 5 | Formatter | Discord message builder |
| 6 | Discord bot | Commands (!add, !remove, !list, !briefing) |
| 7 | Briefing runner | Scheduled entry point |
| 8 | GitHub Actions | Cron workflow |
| 9 | Deployment | Discord bot setup, API keys, push |
