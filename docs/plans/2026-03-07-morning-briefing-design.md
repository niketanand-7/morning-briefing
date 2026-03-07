# Morning Briefing Bot — Design Document

## Overview

A daily morning briefing bot that delivers news and market data to Discord at 8 AM ET on weekdays. The bot also accepts commands to manage a stock watchlist.

## Requirements

- Daily briefing at 8 AM ET (weekdays only)
- News: local (Loudoun County/NoVA), state (Virginia), federal, international
- Sources: CNN, Fox News, Reuters, AP, BBC via RSS feeds
- Market data: futures, pre-market prices for all tracked tickers
- Stock news and sentiment via Finnhub API
- Adjacent stock tracking (sector peers + supply chain relationships)
- Visual flags for big movers (>3% = emoji, >5% = alert)
- Two-way Discord bot: receive briefing + manage ticker list via commands
- Runs on GitHub Actions (free, no server)

## Architecture

- **Language:** Python
- **Scheduler:** GitHub Actions cron (weekdays 8 AM ET)
- **Delivery:** Discord bot (discord.py) hosted as GitHub Action
- **Data storage:** JSON config file in repo for ticker list + adjacent mappings
- **No database required**

## Data Sources

| Data | Source | Cost |
|------|--------|------|
| Local/state news | RSS feeds (Patch Ashburn, local outlets) | Free |
| National news | CNN, Fox News, Reuters, AP RSS feeds | Free |
| International news | Reuters, BBC, AP RSS feeds | Free |
| Pre-market prices & futures | yfinance library | Free |
| Stock news & sentiment | Finnhub API (free tier) | Free |
| Adjacent stock data | yfinance + Finnhub | Free |

## Discord Message Structure

### News Section
- Local (Loudoun/NoVA): top 3 headlines
- Virginia state: top 2 headlines
- Federal/National: top 3 (mix of CNN + Fox + Reuters)
- International: top 3 headlines

### Market Section
- Futures: S&P, Nasdaq, Dow direction + percentages
- All 15 tickers: pre-market price + % change
- Flagging: >3% move gets colored emoji, >5% gets alert emoji + explanation
- Stock-specific news and sentiment
- Adjacent stock movers with context

## Ticker Configuration

### Current Holdings
AMZN, BRK.B, GOOGL, HOOD, META, NBIS, OMAH, PANW, PLTR, QQQ, SMH, SPY, TSLA, VOO, VTI

### Adjacent Stock Mappings
- AMZN -> SHOP, WMT, MSFT (cloud), UPS (logistics)
- GOOGL -> MSFT, SNAP, TTD (ads)
- META -> SNAP, PINS, TTD (ads/social)
- TSLA -> RIVN, LCID, LI, ALB (lithium), PANASONIC
- PANW -> CRWD, FTNT, ZS (cybersecurity)
- PLTR -> AI, SNOW, MDB (data/AI)
- NBIS -> AI-adjacent small caps
- HOOD -> SCHW, IBKR (brokerages)
- BRK.B -> broad market (already covered)
- ETFs (QQQ, SMH, SPY, VOO, VTI) -> sector-level, no specific adjacents

## Discord Bot Commands
- `!add TICKER` — add a ticker to watchlist
- `!remove TICKER` — remove a ticker from watchlist
- `!list` — show current watchlist
- `!briefing` — trigger on-demand briefing

## Flagging Logic
- >3% pre-market move: colored emoji (red/green) + bold
- >5% pre-market move: same + alert prefix + news explanation
- Explanation sourced from latest Finnhub headline for that ticker

## User Details
- Location: Ashburn, Virginia (Loudoun County)
- Briefing time: 8:00 AM ET
- Weekdays only (markets closed weekends)
