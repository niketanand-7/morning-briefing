# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Daily morning briefing Discord bot that delivers news and market data at 8 AM ET on weekdays. Fetches RSS news (local Loudoun County/NoVA, Virginia state, federal, international) and market data (futures, pre-market prices for tracked tickers) with visual flags for big movers. AI-powered sentiment analysis via Perplexity for significant movers. Planned to run on GitHub Actions cron.

## Current Implementation Status

Phases 1-5 are complete (scaffolding, RSS news, market data, stock sentiment, Discord formatter). Remaining phases from `docs/plans/2026-03-07-morning-briefing-implementation.md`: Discord bot with commands (Phase 6), scheduled runner (Phase 7), GitHub Actions workflows (Phase 8), deployment (Phase 9).

## Commands

```bash
# Activate venv
source venv/bin/activate

# Run all tests
python -m pytest tests/ -v

# Run a single test file
python -m pytest tests/test_news.py -v

# Run a single test
python -m pytest tests/test_news.py::TestFetchFeed::test_parses_title_link_and_published -v
```

No requirements.txt exists yet. Dependencies are installed directly in the venv: feedparser, yfinance, python-dotenv, requests, pytest.

## Architecture

```
src/
  config.py      - Env vars (.env via dotenv), JSON config I/O, threshold constants
  news.py        - RSS fetcher (feedparser): fetch_feed(), fetch_category(), fetch_all_news(), format_news_section()
  market.py      - Market data (yfinance): get_futures(), get_premarket_data(), flag_movers()
  sentiment.py   - AI sentiment (Perplexity API): filter_movers(), get_sentiment(), get_all_sentiments()
  formatter.py   - Discord message builders: format_news_message(), format_market_message()
config/
  tickers.json   - Holdings list (15 tickers: AMZN, GOOGL, TSLA, etc.)
  rss_feeds.json - RSS feeds organized by category (local/state/federal/international)
tests/
  test_config.py, test_market.py, test_news.py, test_sentiment.py, test_formatter.py
```

## Key Patterns

- **Config loading**: `src/config.py` defines `CONFIG_DIR = BASE_DIR / "config"`. Functions `load_tickers()`, `save_tickers()`, `load_feeds()` read/write JSON from `config/`. Tests patch `src.config.CONFIG_DIR` with `tmp_path`.
- **API mocking**: Market tests mock `src.market.yf.Ticker`, news tests mock `src.news.feedparser.parse`, sentiment tests mock `requests.post`. No tests hit live APIs.
- **News categories**: Four levels — local, state, federal, international. Each category has multiple RSS feeds in `rss_feeds.json`. `fetch_category()` aggregates and deduplicates across feeds.
- **Flagging thresholds**: >3% move = colored emoji, >5% = alert + explanation (defined in `config.py` as `FLAG_THRESHOLD_MINOR` / `FLAG_THRESHOLD_MAJOR`). `flag_movers()` mutates the data list in-place and returns it.
- **Error resilience**: All modules catch exceptions per-item and return "N/A", empty results, or "Sentiment unavailable" rather than failing the entire briefing. `format_market_message` also guards against N/A values in futures/portfolio.
- **Data flow**: `fetch_all_news()` → `format_news_message()` for news. For markets: `get_premarket_data()` → `flag_movers()` → `get_all_sentiments()` → `format_market_message(futures, portfolio, sentiments)`.

## Environment Variables

Defined in `.env` (see `.env.example`): `DISCORD_BOT_TOKEN`, `DISCORD_CHANNEL_ID`, `FINNHUB_API_KEY`, `PERPLEXITY_API_KEY`. Planned: `DISCORD_WEBHOOK_URL` for GitHub Actions scheduled delivery.
