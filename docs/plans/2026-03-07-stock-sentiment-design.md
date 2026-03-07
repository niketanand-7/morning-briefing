# Stock Sentiment via Perplexity API — Design

## Goal

Add per-ticker sentiment labels to the morning briefing for stocks with significant moves (>3%). Uses the Perplexity API (LLM with built-in web search) to generate a one-liner like: `TSLA: Bullish — Robotaxi launch hype`

## Architecture

New module `src/sentiment.py` that:
1. Takes pre-market data output (already has `change_pct` per ticker)
2. Filters to tickers exceeding `FLAG_THRESHOLD_MINOR` (>3% move)
3. For each mover, calls Perplexity API with a prompt requesting: ticker, bullish/bearish/neutral indicator, and a brief reason
4. Returns a dict of `{ticker: sentiment_label}`

## Data Flow

```
get_premarket_data() -> filter movers > 3% -> for each mover:
  -> Perplexity API (web search + LLM) -> "TSLA: Bullish - Robotaxi launch hype"
  -> attach to briefing output
```

## Integration Points

- **Config**: New `PERPLEXITY_API_KEY` env var in `src/config.py`
- **Formatter**: New section in briefing: `**SENTIMENT (BIG MOVERS)**`
- **Error handling**: If Perplexity fails for a ticker, fall back to "Sentiment unavailable"
- **Run briefing**: Called in `src/run_briefing.py` alongside other data fetches

## Cost

- Perplexity `sonar` model: ~$0.005/query
- Worst case (all 15 tickers move >3%): ~$0.075/day
- Typical day (2-4 movers): ~$0.01-0.02/day

## New Files

- `src/sentiment.py` — Perplexity API calls + filtering logic
- `tests/test_sentiment.py` — Mocked API tests

## Modified Files

- `src/config.py` — Add `PERPLEXITY_API_KEY`
- `src/formatter.py` — Add sentiment section (Phase 5, not yet built)
- `src/run_briefing.py` — Call sentiment after market data (Phase 7, not yet built)
- `.env.example` — Add `PERPLEXITY_API_KEY`

## API Details

- Provider: Perplexity (`sonar` model)
- Endpoint: `https://api.perplexity.ai/chat/completions`
- Auth: Bearer token via `PERPLEXITY_API_KEY`
- One call per mover ticker (only tickers with >3% move)

## Trigger Condition

Only tickers from `get_premarket_data()` where `abs(change_pct) >= FLAG_THRESHOLD_MINOR` (3.0%) get a sentiment query. On quiet days with no big movers, zero API calls are made.
