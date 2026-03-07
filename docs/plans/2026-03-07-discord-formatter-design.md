# Phase 5: Discord Message Formatter — Design

## Overview

Build `src/formatter.py` to transform raw news + market data into two Discord messages:
1. **News message** — date header + 4 news categories
2. **Market message** — futures + portfolio pre-market with flags + inline sentiment for big movers

No generic 2000-char chunking. Two clean, self-contained messages.

## Data Flow

```
fetch_all_news()       -> format_news_message()    -> str (Message 1)
get_futures()          \
get_premarket_data()    -> format_market_message() -> str (Message 2)
flag_movers()          /
get_all_sentiments()  /
```

## Module: `src/formatter.py`

### `format_news_message(news_data) -> str`
- Input: output of `fetch_all_news()` — dict of 4 categories, each `{"headlines": [...], "sources": [...]}`
- Renders date header, then each category via existing `format_news_section()`
- Returns single string

### `format_market_message(futures, portfolio, sentiments) -> str`
- `futures` — from `get_futures()`, dict of name -> `{price, change_pct}`
- `portfolio` — from `get_premarket_data()` + `flag_movers()`, list of `{ticker, price, change_pct, flag}`
- `sentiments` — from `get_all_sentiments()`, dict of ticker -> one-liner (only tickers moving >3%)
- Renders futures summary line, then portfolio table
- Tickers with sentiment get an inline `->` line below them
- Returns single string

## Addition: `src/market.py` — `flag_movers(data)`

- Adds `flag` field to each ticker dict
- `>= 5%` change: direction emoji + warning (e.g. red circle + warning sign)
- `>= 3%` change: direction emoji only (green/red circle)
- `< 3%`: empty string
- Mutates and returns the list

## Example Output

### Message 1 (News)
```
==============================
DAILY BRIEFING — Mar 07, 2026
==============================

**LOCAL (Loudoun/NoVA)**
  [Patch Ashburn] [Headline here](https://...)
  [Loudoun Now] [Headline here](https://...)

**VIRGINIA**
  ...

**FEDERAL/NATIONAL**
  ...

**INTERNATIONAL**
  ...
```

### Message 2 (Markets)
```
==============================
MARKET OVERVIEW
==============================

Futures: S&P 500 +0.3% | Nasdaq +0.5% | Dow +0.1%

**YOUR PORTFOLIO PRE-MARKET**
  **AAPL**  $178.50  +0.8%
  green_circle **TSLA**  $305.00  +5.2%
    -> Bullish - strong delivery numbers reported
  **GOOGL**  $170.00  +1.1%
```

## Tests

- `test_format_news_message` — contains all 4 section headers, headlines, date
- `test_format_news_message_empty` — graceful with empty headlines
- `test_format_market_message` — contains futures, tickers, flags
- `test_format_market_message_with_sentiment` — inline sentiment appears for flagged tickers
- `test_format_market_message_no_sentiment` — works without sentiment data
- `test_flag_movers` — thresholds at 3% and 5%, positive/negative directions
