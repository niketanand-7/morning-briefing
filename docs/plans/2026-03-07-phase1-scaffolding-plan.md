# Phase 1: Project Scaffolding — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Set up the project skeleton with config files, directory structure, virtual environment, and config loading module.

**Architecture:** Flat Python project with `src/` for source, `tests/` for tests, `config/` for JSON data files. Config module loads env vars via `python-dotenv` and JSON configs from disk.

**Tech Stack:** Python 3.13, python-dotenv

---

## Task 1: Create virtual environment and project structure

**Files:**
- Create: `.gitignore`
- Create: `src/__init__.py`
- Create: `tests/__init__.py`

**Step 1: Create the virtual environment**

Run: `cd /Users/niketanand/Desktop/morning-briefing && python3 -m venv venv`

**Step 2: Activate and verify**

Run: `source venv/bin/activate && python --version`
Expected: `Python 3.13.x`

**Step 3: Create `.gitignore`**

```
__pycache__/
*.pyc
.env
venv/
.pytest_cache/
```

**Step 4: Create empty package markers**

```bash
mkdir -p src tests config
touch src/__init__.py tests/__init__.py
```

**Step 5: Commit**

```bash
git add .gitignore src/__init__.py tests/__init__.py
git commit -m "add gitignore and package structure"
```

---

## Task 2: Create config data files

**Files:**
- Create: `config/tickers.json`
- Create: `config/rss_feeds.json`
- Create: `.env.example`

**Step 1: Create `config/tickers.json`**

Holdings only — no adjacent mappings.

```json
{
  "holdings": [
    "AMZN", "BRK-B", "GOOGL", "HOOD", "META",
    "NBIS", "OMAH", "PANW", "PLTR", "QQQ",
    "SMH", "SPY", "TSLA", "VOO", "VTI"
  ]
}
```

**Step 2: Create `config/rss_feeds.json`**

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

**Step 3: Create `.env.example`**

```
DISCORD_BOT_TOKEN=your_discord_bot_token
DISCORD_CHANNEL_ID=your_channel_id
FINNHUB_API_KEY=your_finnhub_api_key
```

**Step 4: Commit**

```bash
git add config/tickers.json config/rss_feeds.json .env.example
git commit -m "add ticker, RSS feed, and env config files"
```

---

## Task 3: Build the config loading module

**Files:**
- Create: `src/config.py`
- Create: `tests/test_config.py`

**Step 1: Install python-dotenv**

Run: `source venv/bin/activate && pip install python-dotenv`

**Step 2: Write the failing test**

```python
# tests/test_config.py
import json
from unittest.mock import patch
from src.config import load_tickers, save_tickers, load_feeds


def test_load_tickers_returns_holdings(tmp_path):
    tickers_file = tmp_path / "tickers.json"
    tickers_file.write_text(json.dumps({"holdings": ["AAPL", "MSFT"]}))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_tickers()
    assert result == {"holdings": ["AAPL", "MSFT"]}


def test_save_tickers_writes_file(tmp_path):
    tickers_file = tmp_path / "tickers.json"
    tickers_file.write_text("{}")
    data = {"holdings": ["AAPL"]}
    with patch("src.config.CONFIG_DIR", tmp_path):
        save_tickers(data)
    saved = json.loads(tickers_file.read_text())
    assert saved == {"holdings": ["AAPL"]}


def test_load_feeds_returns_categories(tmp_path):
    feeds_file = tmp_path / "rss_feeds.json"
    feeds_file.write_text(json.dumps({
        "local": [{"name": "Test", "url": "https://test.com/rss"}]
    }))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_feeds()
    assert "local" in result
    assert result["local"][0]["name"] == "Test"
```

**Step 3: Run test to verify it fails**

Run: `cd /Users/niketanand/Desktop/morning-briefing && source venv/bin/activate && python -m pytest tests/test_config.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.config'`

**Step 4: Write the implementation**

```python
# src/config.py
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

**Step 5: Install pytest and run tests**

Run: `source venv/bin/activate && pip install pytest && python -m pytest tests/test_config.py -v`
Expected: 3 passed

**Step 6: Commit**

```bash
git add src/config.py tests/test_config.py
git commit -m "add config loading module with tests"
```

---

## Summary

| Task | What | Files |
|------|------|-------|
| 1 | Venv + project structure | `.gitignore`, `src/__init__.py`, `tests/__init__.py` |
| 2 | Config data files | `config/tickers.json`, `config/rss_feeds.json`, `.env.example` |
| 3 | Config loading module (TDD) | `src/config.py`, `tests/test_config.py` |
