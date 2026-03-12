# News Category Filtering Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Allow users to configure which news categories (local, state, federal, international) appear in the daily briefing via `config/preferences.json`.

**Architecture:** Add constants and a `load_preferences()` function to `src/config.py`. Update `fetch_all_news()` to accept a category filter list. Update `format_news_message()` to dynamically render only the requested categories. Wire it together in `run_briefing.py`.

**Tech Stack:** Python, pytest, json

**Spec:** `docs/superpowers/specs/2026-03-12-news-category-filtering-design.md`

---

## Chunk 1: Config layer

### Task 1: Add constants and `load_preferences()` to `src/config.py`

**Files:**
- Modify: `src/config.py:1-35`
- Test: `tests/test_config.py`

- [ ] **Step 1: Write failing tests for `load_preferences()`**

Add to `tests/test_config.py`:

```python
import json
from unittest.mock import patch
from src.config import load_preferences, ALL_NEWS_CATEGORIES


def test_load_preferences_returns_categories_from_file(tmp_path):
    prefs = tmp_path / "preferences.json"
    prefs.write_text(json.dumps({"news_categories": ["federal", "international"]}))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == ["federal", "international"]


def test_load_preferences_defaults_when_file_missing(tmp_path):
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == ALL_NEWS_CATEGORIES


def test_load_preferences_defaults_when_key_missing(tmp_path):
    prefs = tmp_path / "preferences.json"
    prefs.write_text(json.dumps({"other_key": "value"}))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == ALL_NEWS_CATEGORIES


def test_load_preferences_defaults_on_invalid_json(tmp_path):
    prefs = tmp_path / "preferences.json"
    prefs.write_text("not valid json{{{")
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == ALL_NEWS_CATEGORIES


def test_load_preferences_filters_invalid_category_names(tmp_path):
    prefs = tmp_path / "preferences.json"
    prefs.write_text(json.dumps({"news_categories": ["federal", "bogus", "international"]}))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == ["federal", "international"]


def test_load_preferences_defaults_when_not_a_list(tmp_path):
    prefs = tmp_path / "preferences.json"
    prefs.write_text(json.dumps({"news_categories": "federal"}))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == ALL_NEWS_CATEGORIES


def test_load_preferences_returns_empty_list_when_all_invalid(tmp_path):
    prefs = tmp_path / "preferences.json"
    prefs.write_text(json.dumps({"news_categories": ["bogus", "nope"]}))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == []
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_config.py -v`
Expected: FAIL — `ImportError: cannot import name 'load_preferences' from 'src.config'`

- [ ] **Step 3: Add constants and implement `load_preferences()`**

Two changes to `src/config.py`:

**(a)** Add `import logging` to the top of the file (after `import json`, line 1):

```python
import json
import logging
```

**(b)** Add the following after line 19 (after `FLAG_THRESHOLD_MAJOR`):

```python
logger = logging.getLogger(__name__)

ALL_NEWS_CATEGORIES = ["local", "state", "federal", "international"]
CATEGORY_MAX_PER_FEED = {"local": 3, "state": 2, "federal": 2, "international": 2}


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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_config.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add src/config.py tests/test_config.py
git commit -m "add load_preferences and news category constants"
```

---

## Chunk 2: News fetching layer

### Task 2: Update `fetch_all_news()` to accept category filter

**Files:**
- Modify: `src/news.py:7,78-84`
- Test: `tests/test_news.py`

- [ ] **Step 1: Write failing tests for filtered `fetch_all_news()`**

Add to `tests/test_news.py` inside the `TestFetchAllNews` class:

```python
    def test_fetches_only_requested_categories(self):
        with patch("src.news.fetch_category") as mock_cat:
            mock_cat.return_value = {"headlines": [], "sources": []}
            result = fetch_all_news(categories=["federal", "international"])
        assert set(result.keys()) == {"federal", "international"}

    def test_uses_correct_max_per_feed_per_category(self):
        with patch("src.news.fetch_category") as mock_cat:
            mock_cat.return_value = {"headlines": [], "sources": []}
            fetch_all_news(categories=["local", "federal"])
        calls = {c.args[0]: c.kwargs.get("max_per_feed", c.args[1] if len(c.args) > 1 else 3) for c in mock_cat.call_args_list}
        assert calls["local"] == 3
        assert calls["federal"] == 2

    def test_defaults_to_all_categories_when_none(self):
        with patch("src.news.fetch_category") as mock_cat:
            mock_cat.return_value = {"headlines": [], "sources": []}
            result = fetch_all_news(categories=None)
        assert set(result.keys()) == {"local", "state", "federal", "international"}

    def test_empty_categories_returns_empty_dict(self):
        with patch("src.news.fetch_category") as mock_cat:
            result = fetch_all_news(categories=[])
        mock_cat.assert_not_called()
        assert result == {}
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_news.py::TestFetchAllNews -v`
Expected: FAIL — `fetch_all_news() got an unexpected keyword argument 'categories'`

- [ ] **Step 3: Update `fetch_all_news()` implementation**

Replace `src/news.py` lines 7 and 78-84. First, update the import at line 7:

```python
from src.config import load_feeds, ALL_NEWS_CATEGORIES, CATEGORY_MAX_PER_FEED
```

Then replace the `fetch_all_news` function (lines 78-84):

```python
def fetch_all_news(categories=None):
    if categories is None:
        categories = ALL_NEWS_CATEGORIES
    return {
        cat: fetch_category(cat, max_per_feed=CATEGORY_MAX_PER_FEED.get(cat, 2))
        for cat in categories
    }
```

- [ ] **Step 4: Run all news tests to verify they pass**

Run: `python -m pytest tests/test_news.py -v`
Expected: All PASS (including existing tests — backwards-compatible)

- [ ] **Step 5: Commit**

```bash
git add src/news.py tests/test_news.py
git commit -m "add category filtering to fetch_all_news"
```

---

## Chunk 3: Formatter layer

### Task 3: Update `format_news_message()` to render dynamically

**Files:**
- Modify: `src/formatter.py:1-17`
- Test: `tests/test_formatter.py`

- [ ] **Step 1: Write failing tests for dynamic formatting**

Add to `tests/test_formatter.py` inside `TestFormatNewsMessage`:

```python
    def test_renders_only_categories_present_in_data(self):
        news = {
            "federal": {"headlines": [{"title": "DC News", "link": "https://ex.com/1", "source": "NPR"}], "sources": []},
            "international": {"headlines": [{"title": "World News", "link": "https://ex.com/2", "source": "BBC"}], "sources": []},
        }
        result = format_news_message(news)
        assert "FEDERAL" in result
        assert "INTERNATIONAL" in result
        assert "LOCAL" not in result
        assert "VIRGINIA" not in result

    def test_preserves_canonical_category_order(self):
        # Pass categories in reverse order — output should still be canonical
        news = {
            "international": {"headlines": [{"title": "World", "link": "https://ex.com/1", "source": "BBC"}], "sources": []},
            "local": {"headlines": [{"title": "Local", "link": "https://ex.com/2", "source": "Patch"}], "sources": []},
        }
        result = format_news_message(news)
        local_pos = result.index("LOCAL")
        intl_pos = result.index("INTERNATIONAL")
        assert local_pos < intl_pos

    def test_handles_empty_news_data(self):
        result = format_news_message({})
        assert "DAILY BRIEFING" in result
        assert "LOCAL" not in result
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_formatter.py::TestFormatNewsMessage -v`
Expected: FAIL — `KeyError: 'local'` (current code hardcodes all four keys)

- [ ] **Step 3: Update `format_news_message()` implementation**

Replace `src/formatter.py` lines 1-17:

```python
# src/formatter.py
from datetime import datetime
from src.config import ALL_NEWS_CATEGORIES
from src.news import format_news_section

CATEGORY_LABELS = {
    "local": "LOCAL (Loudoun/NoVA)",
    "state": "VIRGINIA",
    "federal": "FEDERAL/NATIONAL",
    "international": "INTERNATIONAL",
}


def format_news_message(news_data):
    today = datetime.now().strftime("%b %d, %Y")
    header = f"{'=' * 30}\nDAILY BRIEFING \u2014 {today}\n{'=' * 30}"

    sections = []
    for cat in ALL_NEWS_CATEGORIES:
        if cat in news_data:
            label = CATEGORY_LABELS[cat]
            sections.append(format_news_section(label, news_data[cat]["headlines"]))

    if not sections:
        return header

    return header + "\n\n" + "\n\n".join(sections)
```

- [ ] **Step 4: Run all formatter tests to verify they pass**

Run: `python -m pytest tests/test_formatter.py -v`
Expected: All PASS (existing tests still pass because `_make_news_data()` provides all four keys)

- [ ] **Step 5: Commit**

```bash
git add src/formatter.py tests/test_formatter.py
git commit -m "make format_news_message render dynamic categories"
```

---

## Chunk 4: Wiring and config file

### Task 4: Wire preferences into `run_briefing.py` and create default config

**Files:**
- Modify: `src/run_briefing.py:1-13`
- Create: `config/preferences.json`

- [ ] **Step 1: Update `run_briefing.py` to use preferences**

Replace `src/run_briefing.py` lines 1-13:

```python
# src/run_briefing.py
from src.news import fetch_all_news
from src.market import get_futures, get_premarket_data, flag_movers
from src.sentiment import get_all_sentiments
from src.formatter import format_news_message, format_market_message
from src.config import load_tickers, load_preferences
from src.sender import send_webhook


def build_and_send():
    prefs = load_preferences()
    categories = prefs["news_categories"]

    print(f"Fetching news for: {', '.join(categories)}...")
    news = fetch_all_news(categories=categories)
    news_msg = format_news_message(news)
```

Lines 14-34 remain unchanged (blank line, then market data fetching through end of file).

- [ ] **Step 2: Create `config/preferences.json` with all categories (default)**

```json
{
  "news_categories": ["local", "state", "federal", "international"]
}
```

- [ ] **Step 3: Run full test suite to verify nothing is broken**

Run: `python -m pytest tests/ -v`
Expected: All PASS

- [ ] **Step 4: Commit**

```bash
git add src/run_briefing.py config/preferences.json
git commit -m "wire category preferences into briefing runner"
```

---

## Chunk 5: Final verification

### Task 5: End-to-end verification

- [ ] **Step 1: Run full test suite one more time**

Run: `python -m pytest tests/ -v`
Expected: All PASS

- [ ] **Step 2: Verify preferences filtering works with a quick manual test**

Temporarily edit `config/preferences.json` to `["federal"]`, then:

Run: `python -c "from src.news import fetch_all_news; print(list(fetch_all_news(categories=['federal']).keys()))"`
Expected: `['federal']`

- [ ] **Step 3: Restore `config/preferences.json` to desired defaults**

Set to whatever categories the user wants (e.g., `["federal", "international"]`).

- [ ] **Step 4: Final commit if preferences changed**

```bash
git add config/preferences.json
git commit -m "set default news categories to federal and international"
```
