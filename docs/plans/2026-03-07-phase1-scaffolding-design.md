# Phase 1: Project Scaffolding — Design

## Goal

Set up the project skeleton: directory structure, config files, and the config loading module. Everything needed before writing feature code.

## Decisions

- **Dependency management:** `requirements.txt`, built at the end by `pip freeze` after all packages are installed
- **Virtual environment:** `python3 -m venv venv` for isolation
- **Tickers:** Holdings list only — no adjacent mappings until a future iteration
- **RSS feeds:** Local (Patch Ashburn, Patch Leesburg, Loudoun Now), State (Virginia Mercury, Richmond Times-Dispatch), Federal (CNN, Fox News, Reuters, AP), International (Reuters, BBC, AP)
- **Python version:** 3.13

## Files

| File | Purpose |
|------|---------|
| `.gitignore` | Ignore `__pycache__`, `.env`, `venv/`, `.pytest_cache/` |
| `.env.example` | Document required env vars |
| `config/tickers.json` | Holdings list (15 tickers) |
| `config/rss_feeds.json` | RSS feed URLs organized by category |
| `src/__init__.py` | Package marker |
| `src/config.py` | Load env vars + JSON configs |
| `tests/__init__.py` | Package marker |

## Simplified tickers.json

No adjacent mappings — just a flat holdings list:

```json
{
  "holdings": [
    "AMZN", "BRK-B", "GOOGL", "HOOD", "META",
    "NBIS", "OMAH", "PANW", "PLTR", "QQQ",
    "SMH", "SPY", "TSLA", "VOO", "VTI"
  ]
}
```

## What we're NOT doing

- No `requirements.txt` yet — install as we go, freeze at the end
- No adjacent ticker mappings — future iteration
- No GitHub Actions — local-first development
