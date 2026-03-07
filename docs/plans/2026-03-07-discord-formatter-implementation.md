# Discord Message Formatter — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build `src/formatter.py` and `flag_movers()` in `market.py` to produce two Discord-ready messages (news + markets) from existing module data.

**Architecture:** Two pure formatting functions in `src/formatter.py` — one for news, one for markets. `flag_movers()` added to `src/market.py` to tag tickers with emoji flags based on change %. Sentiment data rendered inline under big movers. No chunking logic — two fixed messages.

**Tech Stack:** Python 3.13, pytest, unittest.mock

---

## Task 1: Add `flag_movers()` to `src/market.py`

**Files:**
- Modify: `src/market.py`
- Modify: `tests/test_market.py`

**Step 1: Write the failing tests**

Add to `tests/test_market.py`:

```python
from src.market import get_futures, get_premarket_data, flag_movers
from src.config import FLAG_THRESHOLD_MINOR, FLAG_THRESHOLD_MAJOR


class TestFlagMovers:
    def test_no_flag_below_minor_threshold(self):
        data = [{"ticker": "AAPL", "price": 150.0, "change_pct": 1.0}]
        result = flag_movers(data)
        assert result[0]["flag"] == ""

    def test_green_flag_for_positive_minor_move(self):
        data = [{"ticker": "TSLA", "price": 300.0, "change_pct": 4.0}]
        result = flag_movers(data)
        assert "\U0001f7e2" in result[0]["flag"]  # green circle
        assert "\u26a0" not in result[0]["flag"]   # no warning

    def test_red_flag_for_negative_minor_move(self):
        data = [{"ticker": "PLTR", "price": 45.0, "change_pct": -3.5}]
        result = flag_movers(data)
        assert "\U0001f534" in result[0]["flag"]  # red circle
        assert "\u26a0" not in result[0]["flag"]

    def test_green_alert_for_positive_major_move(self):
        data = [{"ticker": "TSLA", "price": 310.0, "change_pct": 6.0}]
        result = flag_movers(data)
        assert "\U0001f7e2" in result[0]["flag"]
        assert "\u26a0" in result[0]["flag"]

    def test_red_alert_for_negative_major_move(self):
        data = [{"ticker": "PLTR", "price": 40.0, "change_pct": -7.0}]
        result = flag_movers(data)
        assert "\U0001f534" in result[0]["flag"]
        assert "\u26a0" in result[0]["flag"]

    def test_mutates_and_returns_original_list(self):
        data = [{"ticker": "AAPL", "price": 150.0, "change_pct": 1.0}]
        result = flag_movers(data)
        assert result is data

    def test_handles_mixed_movers(self):
        data = [
            {"ticker": "AAPL", "price": 150.0, "change_pct": 1.0},
            {"ticker": "TSLA", "price": 300.0, "change_pct": 4.5},
            {"ticker": "PLTR", "price": 40.0, "change_pct": -6.0},
        ]
        result = flag_movers(data)
        assert result[0]["flag"] == ""
        assert result[1]["flag"] != ""
        assert result[2]["flag"] != ""
```

**Step 2: Run tests to verify they fail**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_market.py::TestFlagMovers -v`
Expected: FAIL — `ImportError: cannot import name 'flag_movers'`

**Step 3: Implement `flag_movers` in `src/market.py`**

Add to bottom of `src/market.py`:

```python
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

**Step 4: Run tests to verify they pass**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_market.py -v`
Expected: All pass (existing 6 + new 7 = 13 tests)

**Step 5: Commit**

```bash
git add src/market.py tests/test_market.py
git commit -m "add flag_movers to market module"
```

---

## Task 2: Build `format_news_message()` in `src/formatter.py`

**Files:**
- Create: `src/formatter.py`
- Create: `tests/test_formatter.py`

**Context:** `fetch_all_news()` returns:
```python
{
    "local": {"headlines": [{"title": "...", "link": "...", "source": "..."}], "sources": [...]},
    "state": {"headlines": [...], "sources": [...]},
    "federal": {"headlines": [...], "sources": [...]},
    "international": {"headlines": [...], "sources": [...]},
}
```
The existing `format_news_section(title, headlines)` in `src/news.py` renders a single category.

**Step 1: Write the failing tests**

Create `tests/test_formatter.py`:

```python
# tests/test_formatter.py
from unittest.mock import patch
from src.formatter import format_news_message


class TestFormatNewsMessage:
    def _make_news_data(self, local=None, state=None, federal=None, international=None):
        return {
            "local": {"headlines": local or [], "sources": []},
            "state": {"headlines": state or [], "sources": []},
            "federal": {"headlines": federal or [], "sources": []},
            "international": {"headlines": international or [], "sources": []},
        }

    def test_contains_date_header(self):
        news = self._make_news_data()
        with patch("src.formatter.datetime") as mock_dt:
            mock_dt.now.return_value.strftime.return_value = "Mar 07, 2026"
            result = format_news_message(news)
        assert "DAILY BRIEFING" in result
        assert "Mar 07, 2026" in result

    def test_contains_all_four_section_headers(self):
        news = self._make_news_data()
        result = format_news_message(news)
        assert "LOCAL" in result
        assert "VIRGINIA" in result
        assert "FEDERAL" in result
        assert "INTERNATIONAL" in result

    def test_includes_headline_text_and_links(self):
        news = self._make_news_data(
            local=[{"title": "Loudoun Event", "link": "https://ex.com/1", "source": "Patch"}],
            federal=[{"title": "DC News", "link": "https://ex.com/2", "source": "CNN"}],
        )
        result = format_news_message(news)
        assert "Loudoun Event" in result
        assert "DC News" in result
        assert "https://ex.com/1" in result

    def test_handles_all_empty_categories(self):
        news = self._make_news_data()
        result = format_news_message(news)
        assert "No headlines" in result
```

**Step 2: Run tests to verify they fail**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_formatter.py::TestFormatNewsMessage -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.formatter'`

**Step 3: Implement `format_news_message`**

Create `src/formatter.py`:

```python
# src/formatter.py
from datetime import datetime
from src.news import format_news_section


def format_news_message(news_data):
    today = datetime.now().strftime("%b %d, %Y")
    header = f"{'=' * 30}\nDAILY BRIEFING \u2014 {today}\n{'=' * 30}"

    sections = [
        format_news_section("LOCAL (Loudoun/NoVA)", news_data["local"]["headlines"]),
        format_news_section("VIRGINIA", news_data["state"]["headlines"]),
        format_news_section("FEDERAL/NATIONAL", news_data["federal"]["headlines"]),
        format_news_section("INTERNATIONAL", news_data["international"]["headlines"]),
    ]

    return header + "\n\n" + "\n\n".join(sections)
```

**Step 4: Run tests to verify they pass**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_formatter.py::TestFormatNewsMessage -v`
Expected: 4 passed

**Step 5: Commit**

```bash
git add src/formatter.py tests/test_formatter.py
git commit -m "add format_news_message to formatter"
```

---

## Task 3: Build `format_market_message()` in `src/formatter.py`

**Files:**
- Modify: `src/formatter.py`
- Modify: `tests/test_formatter.py`

**Context:**
- `futures`: `{"S&P 500": {"price": 5000, "change_pct": 0.3}, ...}`
- `portfolio`: `[{"ticker": "AAPL", "price": 150.0, "change_pct": 1.0, "flag": ""}, ...]` (after `flag_movers`)
- `sentiments`: `{"TSLA": "Bullish - strong delivery numbers"}` (only tickers >3%)

**Step 1: Write the failing tests**

Append to `tests/test_formatter.py`:

```python
from src.formatter import format_news_message, format_market_message


class TestFormatMarketMessage:
    def test_contains_market_header(self):
        futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
        result = format_market_message(futures, [], {})
        assert "MARKET OVERVIEW" in result

    def test_contains_futures_data(self):
        futures = {
            "S&P 500": {"price": 5000, "change_pct": 0.3},
            "Nasdaq": {"price": 18000, "change_pct": -0.5},
            "Dow": {"price": 40000, "change_pct": 0.1},
        }
        result = format_market_message(futures, [], {})
        assert "S&P 500" in result
        assert "+0.3%" in result
        assert "Nasdaq" in result
        assert "-0.5%" in result

    def test_contains_portfolio_tickers(self):
        futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
        portfolio = [
            {"ticker": "AAPL", "price": 178.50, "change_pct": 0.8, "flag": ""},
            {"ticker": "GOOGL", "price": 170.0, "change_pct": 1.1, "flag": ""},
        ]
        result = format_market_message(futures, portfolio, {})
        assert "AAPL" in result
        assert "$178.5" in result
        assert "GOOGL" in result

    def test_includes_flags_for_movers(self):
        futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
        portfolio = [
            {"ticker": "TSLA", "price": 305.0, "change_pct": 5.2, "flag": "\U0001f7e2 \u26a0\ufe0f"},
        ]
        result = format_market_message(futures, portfolio, {})
        assert "\U0001f7e2" in result

    def test_inline_sentiment_for_movers(self):
        futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
        portfolio = [
            {"ticker": "TSLA", "price": 305.0, "change_pct": 5.2, "flag": "\U0001f7e2 \u26a0\ufe0f"},
            {"ticker": "AAPL", "price": 178.50, "change_pct": 0.8, "flag": ""},
        ]
        sentiments = {"TSLA": "Bullish - strong delivery numbers"}
        result = format_market_message(futures, portfolio, sentiments)
        assert "Bullish - strong delivery numbers" in result
        # Sentiment should NOT appear for AAPL (no sentiment entry)
        lines = result.split("\n")
        aapl_idx = next(i for i, l in enumerate(lines) if "AAPL" in l)
        # Line after AAPL should not be a sentiment line
        if aapl_idx + 1 < len(lines):
            assert "\u2192" not in lines[aapl_idx + 1] or "AAPL" not in lines[aapl_idx + 1]

    def test_no_sentiment_section_when_empty(self):
        futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
        portfolio = [
            {"ticker": "AAPL", "price": 178.50, "change_pct": 0.8, "flag": ""},
        ]
        result = format_market_message(futures, portfolio, {})
        assert "\u2192" not in result

    def test_empty_portfolio(self):
        futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
        result = format_market_message(futures, [], {})
        assert "PORTFOLIO" in result
```

**Step 2: Run tests to verify they fail**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_formatter.py::TestFormatMarketMessage -v`
Expected: FAIL — `ImportError: cannot import name 'format_market_message'`

**Step 3: Implement `format_market_message`**

Add to `src/formatter.py`:

```python
def format_market_message(futures, portfolio, sentiments):
    header = f"{'=' * 30}\nMARKET OVERVIEW\n{'=' * 30}"

    # Futures line
    futures_parts = []
    for name, data in futures.items():
        sign = "+" if data["change_pct"] >= 0 else ""
        futures_parts.append(f"{name} {sign}{data['change_pct']}%")
    futures_line = "Futures: " + " | ".join(futures_parts)

    # Portfolio
    portfolio_lines = ["**YOUR PORTFOLIO PRE-MARKET**"]
    for item in portfolio:
        sign = "+" if item["change_pct"] >= 0 else ""
        flag = item.get("flag", "")
        prefix = f"{flag} " if flag else "  "
        portfolio_lines.append(
            f"{prefix}**{item['ticker']}**  ${item['price']}  {sign}{item['change_pct']}%"
        )
        if item["ticker"] in sentiments:
            portfolio_lines.append(f"    \u2192 {sentiments[item['ticker']]}")

    parts = [header, "", futures_line, "", "\n".join(portfolio_lines)]
    return "\n".join(parts)
```

**Step 4: Run tests to verify they pass**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/test_formatter.py -v`
Expected: All 11 tests pass (4 news + 7 market)

**Step 5: Commit**

```bash
git add src/formatter.py tests/test_formatter.py
git commit -m "add format_market_message to formatter"
```

---

## Task 4: Run full test suite and verify

**Step 1: Run all tests**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -m pytest tests/ -v`
Expected: All tests pass across test_config, test_news, test_market, test_sentiment, test_formatter

**Step 2: Verify no import issues**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python -c "from src.formatter import format_news_message, format_market_message; print('OK')"`
Expected: `OK`
