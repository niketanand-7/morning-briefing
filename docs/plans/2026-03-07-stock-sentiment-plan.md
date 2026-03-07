# Stock Sentiment (Perplexity API) — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add per-ticker sentiment labels (e.g. "TSLA: Bullish — Robotaxi hype") to the morning briefing for stocks with >3% moves, using the Perplexity API for live web-search-powered analysis.

**Architecture:** New `src/sentiment.py` module filters big movers from pre-market data, queries Perplexity's `sonar` model for each, and returns structured sentiment strings. Integrates into the existing briefing pipeline between market data and formatting.

**Tech Stack:** Python `requests` library, Perplexity API (OpenAI-compatible chat completions endpoint)

---

## Phase 1: Core Sentiment Module

### Task 1: Add PERPLEXITY_API_KEY to config

**Files:**
- Modify: `src/config.py:13` (add new env var after FINNHUB_API_KEY)
- Modify: `.env.example:3` (add new line)

**Step 1: Add the env var to config.py**

In `src/config.py`, add this line after line 13 (`FINNHUB_API_KEY = ...`):

```python
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
```

**Step 2: Add to .env.example**

Append to `.env.example`:

```
PERPLEXITY_API_KEY=your_perplexity_api_key
```

**Step 3: Commit**

```bash
git add src/config.py .env.example
git commit -m "add PERPLEXITY_API_KEY to config"
```

---

### Task 2: Write failing tests for sentiment module

**Files:**
- Create: `tests/test_sentiment.py`

**Step 1: Write the failing tests**

```python
# tests/test_sentiment.py
from unittest.mock import patch, MagicMock
from src.sentiment import filter_movers, get_sentiment


class TestFilterMovers:
    def test_filters_above_threshold(self):
        data = [
            {"ticker": "AAPL", "price": 150.0, "change_pct": 1.0},
            {"ticker": "TSLA", "price": 300.0, "change_pct": 4.5},
            {"ticker": "PLTR", "price": 45.0, "change_pct": -6.0},
        ]
        result = filter_movers(data)
        tickers = [r["ticker"] for r in result]
        assert "TSLA" in tickers
        assert "PLTR" in tickers
        assert "AAPL" not in tickers

    def test_returns_empty_when_no_movers(self):
        data = [
            {"ticker": "AAPL", "price": 150.0, "change_pct": 0.5},
            {"ticker": "MSFT", "price": 400.0, "change_pct": -1.2},
        ]
        result = filter_movers(data)
        assert result == []


class TestGetSentiment:
    @patch("src.sentiment.requests.post")
    def test_returns_sentiment_for_mover(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {"message": {"content": "Bullish — Robotaxi launch hype driving momentum"}}
            ]
        }
        mock_post.return_value = mock_response

        result = get_sentiment("TSLA", 4.5)
        assert "Bullish" in result
        assert "TSLA" not in result  # function returns just the label, caller adds ticker
        mock_post.assert_called_once()

    @patch("src.sentiment.requests.post")
    def test_returns_fallback_on_api_error(self, mock_post):
        mock_post.side_effect = Exception("API timeout")

        result = get_sentiment("TSLA", 4.5)
        assert "unavailable" in result.lower()

    @patch("src.sentiment.requests.post")
    def test_returns_fallback_on_bad_status(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.json.return_value = {}
        mock_post.return_value = mock_response

        result = get_sentiment("TSLA", 4.5)
        assert "unavailable" in result.lower()
```

**Step 2: Run tests to verify they fail**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_sentiment.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.sentiment'`

**Step 3: Commit**

```bash
git add tests/test_sentiment.py
git commit -m "add failing tests for sentiment module"
```

---

### Task 3: Implement sentiment module

**Files:**
- Create: `src/sentiment.py`

**Step 1: Write the implementation**

```python
# src/sentiment.py
import requests
from src.config import PERPLEXITY_API_KEY, FLAG_THRESHOLD_MINOR

PERPLEXITY_URL = "https://api.perplexity.ai/chat/completions"
PERPLEXITY_MODEL = "sonar"


def filter_movers(premarket_data):
    return [
        item for item in premarket_data
        if isinstance(item.get("change_pct"), (int, float))
        and abs(item["change_pct"]) >= FLAG_THRESHOLD_MINOR
    ]


def get_sentiment(ticker, change_pct):
    direction = "up" if change_pct > 0 else "down"
    prompt = (
        f"{ticker} stock is {direction} {abs(change_pct):.1f}% today. "
        f"What is the latest news and market sentiment for {ticker}? "
        f"Reply in exactly one sentence with: Bullish, Bearish, or Neutral, "
        f"followed by a dash and a brief reason (under 15 words)."
    )
    try:
        response = requests.post(
            PERPLEXITY_URL,
            headers={
                "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": PERPLEXITY_MODEL,
                "messages": [
                    {"role": "system", "content": "You are a concise stock market analyst."},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=15,
        )
        if response.status_code != 200:
            return "Sentiment unavailable"
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return "Sentiment unavailable"


def get_all_sentiments(premarket_data):
    movers = filter_movers(premarket_data)
    sentiments = {}
    for item in movers:
        label = get_sentiment(item["ticker"], item["change_pct"])
        sentiments[item["ticker"]] = label
    return sentiments
```

**Step 2: Run tests to verify they pass**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_sentiment.py -v`
Expected: 5 passed

**Step 3: Commit**

```bash
git add src/sentiment.py
git commit -m "add sentiment module with Perplexity API"
```

---

## Phase 2: Integration Tests

### Task 4: Test get_all_sentiments end-to-end flow

**Files:**
- Modify: `tests/test_sentiment.py` (add new test class)

**Step 1: Add integration test**

Append to `tests/test_sentiment.py`:

```python
class TestGetAllSentiments:
    @patch("src.sentiment.requests.post")
    def test_queries_only_movers(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {"message": {"content": "Bullish — Strong earnings beat"}}
            ]
        }
        mock_post.return_value = mock_response

        premarket = [
            {"ticker": "AAPL", "price": 150.0, "change_pct": 0.5},
            {"ticker": "TSLA", "price": 300.0, "change_pct": 4.5},
            {"ticker": "PLTR", "price": 45.0, "change_pct": -6.0},
        ]
        result = get_all_sentiments(premarket)
        assert "TSLA" in result
        assert "PLTR" in result
        assert "AAPL" not in result
        assert mock_post.call_count == 2

    @patch("src.sentiment.requests.post")
    def test_returns_empty_when_no_movers(self, mock_post):
        premarket = [
            {"ticker": "AAPL", "price": 150.0, "change_pct": 0.5},
        ]
        result = get_all_sentiments(premarket)
        assert result == {}
        mock_post.assert_not_called()
```

Add this import at the top of the file if not already present:

```python
from src.sentiment import filter_movers, get_sentiment, get_all_sentiments
```

**Step 2: Run tests to verify they pass**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_sentiment.py -v`
Expected: 7 passed

**Step 3: Commit**

```bash
git add tests/test_sentiment.py
git commit -m "add integration tests for get_all_sentiments"
```

---

## Summary

| Task | What | Files |
|------|------|-------|
| 1 | Add Perplexity API key to config | `src/config.py`, `.env.example` |
| 2 | Write failing tests for sentiment | `tests/test_sentiment.py` |
| 3 | Implement sentiment module | `src/sentiment.py` |
| 4 | Add integration tests | `tests/test_sentiment.py` |

**Note:** Integration with the formatter (`src/formatter.py`) and briefing runner (`src/run_briefing.py`) is deferred until those modules exist (Phases 5 and 7 of the main implementation plan). The sentiment module exposes `get_all_sentiments(premarket_data)` which returns a `dict[str, str]` ready to be consumed by the formatter.
