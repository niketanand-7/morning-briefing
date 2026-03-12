# News Category Filtering

## Problem

The daily briefing always sends all four news categories (local, state, federal, international). There is no way to configure which categories are included, so the message is longer than needed when only certain categories are relevant.

## Solution

Add a `config/preferences.json` file that controls which news categories are included in the briefing. The system reads this at runtime and only fetches/formats the selected categories.

## Config File

**`config/preferences.json`**

```json
{
  "news_categories": ["federal", "international"]
}
```

- Valid values: `"local"`, `"state"`, `"federal"`, `"international"` (must match keys in `rss_feeds.json`)
- If the file is missing, contains invalid JSON, or `news_categories` is not a list of strings, defaults to all four categories and logs a warning
- Invalid category names (e.g., typos like `"internation"`) are silently filtered out with a logged warning
- Duplicates are ignored (dict key overwrite makes them benign)
- Empty list skips the news section entirely

## Changes

### `src/config.py`

Add `ALL_NEWS_CATEGORIES` constant: `["local", "state", "federal", "international"]`

Add `CATEGORY_MAX_PER_FEED` dict to preserve per-category limits:
```python
CATEGORY_MAX_PER_FEED = {"local": 3, "state": 2, "federal": 2, "international": 2}
```

Add `load_preferences()`:
- Reads `config/preferences.json`
- If file doesn't exist or JSON is malformed, returns `{"news_categories": ALL_NEWS_CATEGORIES}` and logs a warning
- If `news_categories` is not a list, falls back to all categories
- Filters out any values not in `ALL_NEWS_CATEGORIES`, logging a warning for each invalid entry
- Returns the parsed and validated dict

### `src/news.py`

Update `fetch_all_news(categories=None)`:
- Accept optional `categories` list parameter
- Only fetch categories present in the list
- Use `CATEGORY_MAX_PER_FEED` dict to look up `max_per_feed` per category (preserving current behavior: local=3, others=2)
- Default to all four if `categories` is `None`

### `src/formatter.py`

Add `CATEGORY_LABELS` dict mapping category keys to display names:
- `"local"` -> `"LOCAL (Loudoun/NoVA)"`
- `"state"` -> `"VIRGINIA"`
- `"federal"` -> `"FEDERAL/NATIONAL"`
- `"international"` -> `"INTERNATIONAL"`

Update `format_news_message(news_data)`:
- Iterate over `ALL_NEWS_CATEGORIES` order, skipping any not present in `news_data` — this preserves canonical ordering regardless of input
- Look up display names from `CATEGORY_LABELS`
- If `news_data` is empty, return just the header with no sections

### `src/run_briefing.py`

Update `build_and_send()`:
- Call `load_preferences()` to get the category list
- Pass `categories` to `fetch_all_news()`

### Tests

- `test_config.py`: Test `load_preferences()` with valid file, missing file, missing key, invalid JSON, invalid category names, and non-list values
- `test_news.py`: Test `fetch_all_news(categories=["federal"])` only fetches federal and uses correct `max_per_feed`
- `test_formatter.py`: Test `format_news_message()` renders only sections present in data, respects canonical ordering, handles empty data

## Backwards Compatibility

Fully backwards-compatible. Without `preferences.json`, behavior is identical to current.
